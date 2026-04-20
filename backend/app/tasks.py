from __future__ import annotations

from datetime import datetime, timedelta, timezone

from celery import shared_task
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.db.enums import ScheduledJobStatus, ScheduledJobType, TeacherStatus, TopicStatus
from app.db.models import ScheduledJob, SubjectAssignment, Teacher, Topic, TopicContentItem
from app.db.session import SessionLocal


@shared_task(name="app.tasks.run_scheduler")
def run_scheduler() -> dict:
    """
    MVP scheduler:
    - Finds upcoming topics (teach_date within lead window)
    - Creates one ScheduledJob per (teacher, topic) for video sends if primary content exists
    - Skips topics with missing content

    This intentionally avoids WhatsApp provider integration in this first scaffold.
    """
    now = datetime.now(timezone.utc)
    created = 0
    skipped = 0

    with SessionLocal() as db:
        # NOTE: real logic must be school-timezone aware; scaffold uses UTC and teach_date comparisons.
        upcoming_topics = db.scalars(
            select(Topic).where(Topic.teach_date >= now.date()).order_by(Topic.teach_date.asc())
        ).all()

        for topic in upcoming_topics:
            has_primary = db.scalar(
                select(TopicContentItem.id).where(and_(TopicContentItem.topic_id == topic.id, TopicContentItem.is_primary.is_(True)))
            )
            if not has_primary:
                topic.status = TopicStatus.content_missing
                db.commit()
                skipped += 1
                continue

            # Find assigned teachers for the topic curriculum
            teacher_ids = db.scalars(
                select(Teacher.id)
                .join(SubjectAssignment, SubjectAssignment.teacher_id == Teacher.id)
                .where(
                    and_(
                        SubjectAssignment.curriculum_id == topic.curriculum_id,
                        Teacher.status == TeacherStatus.active,
                    )
                )
            ).all()

            for teacher_id in teacher_ids:
                # naive scheduled_at: now + 1 minute (replace with teach_date - lead_days and school send_time)
                scheduled_at = now + timedelta(minutes=1)
                exists = db.scalar(
                    select(ScheduledJob.id).where(
                        and_(
                            ScheduledJob.teacher_id == teacher_id,
                            ScheduledJob.topic_id == topic.id,
                            ScheduledJob.job_type == ScheduledJobType.video,
                        )
                    )
                )
                if exists:
                    continue

                db.add(
                    ScheduledJob(
                        teacher_id=teacher_id,
                        topic_id=topic.id,
                        job_type=ScheduledJobType.video,
                        scheduled_at=scheduled_at,
                        status=ScheduledJobStatus.pending,
                    )
                )
                created += 1

            topic.status = TopicStatus.scheduled
            db.commit()

    return {"created_jobs": created, "skipped_topics": skipped}

