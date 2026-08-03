from __future__ import annotations

from datetime import datetime, timedelta, timezone

from celery import shared_task
from sqlalchemy import and_, select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.enums import ScheduledJobStatus, ScheduledJobType, TeacherStatus, TopicStatus
from app.models.models import ScheduledJob, SubjectAssignment, Teacher, Topic, TopicContentItem
from app.workers.whatsapp import send_scheduled_job


@shared_task(name="app.workers.scheduler.run_nightly_scheduler")
def run_nightly_scheduler():
    """
    MVP scheduler (dev-friendly):
    - Scans upcoming topics for active schools and assigned teachers
    - Creates ScheduledJob rows idempotently (unique constraint)
    - Enqueues WhatsApp send tasks at/after scheduled_at

    Production notes (PRD):
    - Use each school's timezone + send_time
    - Respect lead_days (topic.teach_date - lead_days)
    - Stagger in batches (50/min) across a 2h window for large schools
    """
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        # Simplified: only topics that have a primary content item.
        primary_links = (
            select(TopicContentItem.topic_id)
            .where(TopicContentItem.is_primary.is_(True))
            .subquery()
        )

        # Simplified upcoming window for dev: next 7 days.
        upcoming_start = (now.date())
        upcoming_end = (now.date() + timedelta(days=7))

        topics = list(
            db.scalars(
                select(Topic)
                .where(
                    and_(
                        Topic.teach_date >= upcoming_start,
                        Topic.teach_date <= upcoming_end,
                        Topic.id.in_(select(primary_links.c.topic_id)),
                    )
                )
            ).all()
        )

        for topic in topics:
            # Find teachers assigned to the curriculum.
            teacher_ids = list(
                db.scalars(
                    select(Teacher.id)
                    .join(SubjectAssignment, SubjectAssignment.teacher_id == Teacher.id)
                    .where(
                        and_(
                            SubjectAssignment.curriculum_id == topic.curriculum_id,
                            Teacher.status == TeacherStatus.active.value,
                        )
                    )
                ).all()
            )

            # Dev scheduled time: 1 minute from now.
            scheduled_at = now + timedelta(minutes=1)

            for teacher_id in teacher_ids:
                job = ScheduledJob(
                    topic_id=topic.id,
                    teacher_id=teacher_id,
                    job_type=ScheduledJobType.video.value,
                    scheduled_at=scheduled_at,
                    status=ScheduledJobStatus.pending.value,
                )
                db.add(job)
                try:
                    db.flush()
                except Exception:
                    db.rollback()
                    continue  # already exists (idempotent)

                send_scheduled_job.delay(job_id=job.id)

            topic.status = TopicStatus.scheduled.value

        db.commit()


@shared_task(name="app.workers.scheduler.recover_stuck_jobs")
def recover_stuck_jobs():
    """Hourly recovery: re-enqueue pending jobs that are past scheduled_at."""
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        jobs = list(
            db.scalars(
                select(ScheduledJob).where(
                    and_(
                        ScheduledJob.status == ScheduledJobStatus.pending.value,
                        ScheduledJob.scheduled_at <= now - timedelta(minutes=2),
                    )
                )
            ).all()
        )
        for job in jobs:
            send_scheduled_job.delay(job_id=job.id)
        db.commit()

