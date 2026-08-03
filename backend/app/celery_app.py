from __future__ import annotations

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "edcoach",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.scheduler",
        "app.workers.whatsapp",
        "app.workers.aggregations",
    ],
)

celery_app.conf.update(
    timezone="UTC",
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_default_queue="default",
    beat_schedule={
        "scheduler-nightly": {
            "task": "app.workers.scheduler.run_nightly_scheduler",
            "schedule": 60.0,  # dev: every minute; set to crontab(hour=0, minute=0) in prod
        },
        "metrics-aggregate": {
            "task": "app.workers.aggregations.refresh_aggregates",
            "schedule": 900.0,  # every 15 minutes
        },
        "scheduledjob-recovery": {
            "task": "app.workers.scheduler.recover_stuck_jobs",
            "schedule": 3600.0,
        },
    },
)

