import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.models import (
    ContentItem,
    Curriculum,
    EngagementLog,
    ScheduledJob,
    School,
    SubjectAssignment,
    Teacher,
    Topic,
    TopicContentItem,
)
from app.workers.scheduler import recover_stuck_jobs, run_nightly_scheduler
from app.workers.whatsapp import process_inbound_webhook, send_scheduled_job

from helpers import unique_phone


def _make_graph(db, *, teach_date=None, with_content=True, teacher_status="active", teacher_phone=None):
    school = School(name=f"WS {uuid.uuid4().hex[:8]}", status="active")
    db.add(school)
    db.flush()
    curriculum = Curriculum(school_id=school.id, subject="Math", grade="9", status="active")
    db.add(curriculum)
    db.flush()
    topic = Topic(
        curriculum_id=curriculum.id,
        title=f"Topic {uuid.uuid4().hex[:8]}",
        teach_date=teach_date or date.today() + timedelta(days=2),
        status="content_missing",
    )
    db.add(topic)
    db.flush()
    content = link = None
    if with_content:
        content = ContentItem(
            title="Video",
            subject_tags=["Math"],
            grade_tags=["9"],
            video_url=f"https://cdn.test/{uuid.uuid4().hex}.mp4",
            status="approved",
        )
        db.add(content)
        db.flush()
        link = TopicContentItem(topic_id=topic.id, content_item_id=content.id, is_primary=True)
        db.add(link)
    teacher = Teacher(
        name="Worker Teacher",
        phone=teacher_phone or unique_phone(),
        school_id=school.id,
        status=teacher_status,
    )
    db.add(teacher)
    db.flush()
    db.add(SubjectAssignment(teacher_id=teacher.id, curriculum_id=curriculum.id))
    db.commit()
    return {"school": school, "curriculum": curriculum, "topic": topic, "content": content, "link": link, "teacher": teacher}


def _pending_job(db, topic_id, teacher_id, *, scheduled_at=None):
    job = ScheduledJob(
        topic_id=topic_id,
        teacher_id=teacher_id,
        job_type="video",
        scheduled_at=scheduled_at or datetime.now(timezone.utc),
        status="pending",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def test_inbound_stop_sets_opted_out(db):
    graph = _make_graph(db)
    process_inbound_webhook({"from": graph["teacher"].phone, "text": "STOP"})
    db.expire_all()
    assert db.get(Teacher, graph["teacher"].id).status == "opted_out"
    with SessionLocal() as s:
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.teacher_id == graph["teacher"].id)).all())
        assert any(log.event_type == "opted_out" for log in logs)


def test_inbound_start_reactivates(db):
    graph = _make_graph(db, teacher_status="opted_out")
    process_inbound_webhook({"from": graph["teacher"].phone, "text": "START"})
    db.expire_all()
    assert db.get(Teacher, graph["teacher"].id).status == "active"


@pytest.mark.parametrize("cmd", ["HELP", "SCORES"])
def test_inbound_help_and_scores_no_crash(db, cmd):
    graph = _make_graph(db)
    process_inbound_webhook({"from": graph["teacher"].phone, "text": cmd})
    db.expire_all()
    assert db.get(Teacher, graph["teacher"].id).status == "active"
    with SessionLocal() as s:
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.teacher_id == graph["teacher"].id)).all())
        assert any(log.event_type == "inbound" for log in logs)


def test_send_scheduled_job_success(db):
    graph = _make_graph(db)
    job = _pending_job(db, graph["topic"].id, graph["teacher"].id)
    send_scheduled_job(job.id)
    db.expire_all()
    refreshed = db.get(ScheduledJob, job.id)
    assert refreshed.status == "sent"
    assert refreshed.sent_at is not None
    with SessionLocal() as s:
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.topic_id == graph["topic"].id)).all())
        sent = [log for log in logs if log.event_type == "sent"]
        assert sent
        assert sent[0].payload["provider_message_id"] == "dev-null"
        assert sent[0].payload["scheduled_job_id"] == job.id


def test_send_scheduled_job_skipped_without_content(db):
    graph = _make_graph(db, with_content=False)
    job = _pending_job(db, graph["topic"].id, graph["teacher"].id)
    send_scheduled_job(job.id)
    db.expire_all()
    refreshed = db.get(ScheduledJob, job.id)
    assert refreshed.status == "skipped"
    assert refreshed.failure_reason == "Content missing"


def test_run_nightly_scheduler_creates_jobs_idempotently(db):
    graph = _make_graph(db)
    run_nightly_scheduler()
    with SessionLocal() as s:
        jobs = list(s.scalars(select(ScheduledJob).where(ScheduledJob.topic_id == graph["topic"].id)).all())
        assert len(jobs) == 1
        assert jobs[0].teacher_id == graph["teacher"].id
        assert jobs[0].job_type == "video"
    run_nightly_scheduler()
    with SessionLocal() as s:
        jobs = list(s.scalars(select(ScheduledJob).where(ScheduledJob.topic_id == graph["topic"].id)).all())
        assert len(jobs) == 1


def test_run_nightly_scheduler_ignores_topics_without_content(db):
    graph = _make_graph(db, with_content=False)
    run_nightly_scheduler()
    with SessionLocal() as s:
        jobs = list(s.scalars(select(ScheduledJob).where(ScheduledJob.topic_id == graph["topic"].id)).all())
        assert jobs == []


def test_recover_stuck_jobs_resends_past_pending(db):
    graph = _make_graph(db)
    job = _pending_job(db, graph["topic"].id, graph["teacher"].id, scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=10))
    recover_stuck_jobs()
    db.expire_all()
    refreshed = db.get(ScheduledJob, job.id)
    assert refreshed.status == "sent"
    assert refreshed.sent_at is not None


def test_recover_stuck_jobs_leaves_future_pending_untouched(db):
    graph = _make_graph(db)
    job = _pending_job(db, graph["topic"].id, graph["teacher"].id, scheduled_at=datetime.now(timezone.utc) + timedelta(hours=2))
    recover_stuck_jobs()
    db.expire_all()
    assert db.get(ScheduledJob, job.id).status == "pending"
