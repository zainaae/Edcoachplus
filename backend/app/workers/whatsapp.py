from __future__ import annotations

from datetime import datetime, timezone

from celery import shared_task
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.enums import EngagementEventType, ScheduledJobStatus, TeacherStatus
from app.models.models import EngagementLog, ScheduledJob, Teacher, Topic, TopicContentItem, ContentItem
from app.whatsapp.gateway import DevNullGateway
from app.whatsapp.parser import parse_inbound

gateway = DevNullGateway()


@shared_task(name="app.workers.whatsapp.process_inbound_webhook")
def process_inbound_webhook(payload: dict):
    msg = parse_inbound(payload)

    with SessionLocal() as db:
        teacher = db.scalar(select(Teacher).where(Teacher.phone == msg.phone))

        # Always log the inbound event (even if teacher unknown).
        db.add(
            EngagementLog(
                teacher_id=teacher.id if teacher else None,
                topic_id=None,
                content_item_id=None,
                event_type=EngagementEventType.inbound.value,
                payload={"kind": "inbound_webhook", "phone": msg.phone, "text": msg.text, "interactive_row_id": msg.interactive_row_id, "raw": msg.raw},
                created_at=datetime.now(timezone.utc),
            )
        )

        if teacher and msg.text:
            cmd = msg.text.strip().upper()
            if cmd == "STOP":
                teacher.status = TeacherStatus.opted_out.value
                db.add(
                    EngagementLog(
                        teacher_id=teacher.id,
                        topic_id=None,
                        content_item_id=None,
                        event_type=EngagementEventType.opted_out.value,
                        payload={"source": "whatsapp_command"},
                        created_at=datetime.now(timezone.utc),
                    )
                )
            elif cmd == "START":
                teacher.status = TeacherStatus.active.value
                db.add(
                    EngagementLog(
                        teacher_id=teacher.id,
                        topic_id=None,
                        content_item_id=None,
                        event_type=EngagementEventType.delivered.value,
                        payload={"source": "whatsapp_command", "action": "resubscribe"},
                        created_at=datetime.now(timezone.utc),
                    )
                )
            elif cmd == "HELP":
                # TODO: send help response via BSP adapter
                pass
            elif cmd == "SCORES":
                # TODO: query last 5 completed AssessmentResponses + send via BSP adapter
                pass

        db.commit()


@shared_task(name="app.workers.whatsapp.send_scheduled_job")
def send_scheduled_job(job_id: int):
    """
    Sends a scheduled job via the WhatsApp gateway.
    MVP behavior: uses DevNullGateway (no external sends).
    Replace with 360dialog gateway + real template names.
    """
    with SessionLocal() as db:
        job = db.get(ScheduledJob, job_id)
        if not job or job.status != ScheduledJobStatus.pending.value:
            return

        topic = db.get(Topic, job.topic_id)
        teacher = db.get(Teacher, job.teacher_id)
        if not topic or not teacher:
            job.status = ScheduledJobStatus.failed.value
            job.failure_reason = "Missing topic/teacher"
            db.commit()
            return

        # Primary content item
        link = db.scalar(
            select(TopicContentItem).where(
                TopicContentItem.topic_id == topic.id,
                TopicContentItem.is_primary.is_(True),
            )
        )
        content: ContentItem | None = db.get(ContentItem, link.content_item_id) if link else None
        if not content:
            job.status = ScheduledJobStatus.skipped.value
            job.failure_reason = "Content missing"
            db.commit()
            return

        result = gateway.send_video_template(
            to_phone=teacher.phone,
            template_name="VIDEO_SEND_TEMPLATE",
            variables=[teacher.name, topic.title, topic.curriculum.subject if hasattr(topic, "curriculum") else "", ""],
            video_url=content.video_url,
        )

        if result.ok:
            job.status = ScheduledJobStatus.sent.value
            job.sent_at = datetime.now(timezone.utc)
            db.add(
                EngagementLog(
                    teacher_id=teacher.id,
                    topic_id=topic.id,
                    content_item_id=content.id,
                    event_type=EngagementEventType.sent.value,
                    payload={"scheduled_job_id": job.id, "provider_message_id": result.provider_message_id},
                    created_at=datetime.now(timezone.utc),
                )
            )
        else:
            job.status = ScheduledJobStatus.failed.value
            job.failure_reason = result.error or "Send failed"
            db.add(
                EngagementLog(
                    teacher_id=teacher.id,
                    topic_id=topic.id,
                    content_item_id=content.id,
                    event_type=EngagementEventType.failed.value,
                    payload={"scheduled_job_id": job.id, "error": job.failure_reason},
                    created_at=datetime.now(timezone.utc),
                )
            )

        db.commit()

