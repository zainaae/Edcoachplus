from __future__ import annotations

from celery import Celery

from app.config import settings


celery_app = Celery(
    "edcoach",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks"],
)

celery_app.conf.timezone = "UTC"
celery_app.conf.task_track_started = True

# Celery Beat schedule placeholder (nightly scheduler + 15-min aggregations)
celery_app.conf.beat_schedule = {
    "nightly-scheduler": {
        "task": "app.tasks.run_scheduler",
        "schedule": 60.0 * 60.0 * 24.0,  # daily; replace with crontab later
    },
}

