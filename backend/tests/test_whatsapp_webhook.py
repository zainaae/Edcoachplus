from sqlalchemy import select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.enums import EngagementEventType
from app.models.models import EngagementLog, Teacher

from helpers import unique_phone


def test_verify_webhook_success_returns_challenge(client):
    resp = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": settings.whatsapp_webhook_verify_token,
            "hub.challenge": "987654321",
        },
    )
    assert resp.status_code == 200
    assert resp.json() == 987654321


def test_verify_webhook_wrong_token(client):
    resp = client.get(
        "/api/whatsapp/webhook",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "123"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"ok": False}


def test_verify_webhook_missing_mode(client):
    resp = client.get(
        "/api/whatsapp/webhook",
        params={"hub.verify_token": settings.whatsapp_webhook_verify_token, "hub.challenge": "123"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"ok": False}


def test_inbound_known_teacher_records_engagement(client, db, school):
    teacher = Teacher(name="WA Teacher", phone=unique_phone(), school_id=school.id, status="active")
    db.add(teacher)
    db.commit()
    db.refresh(teacher)

    resp = client.post("/api/whatsapp/webhook", json={"from": teacher.phone, "text": "hello"})
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}

    with SessionLocal() as s:
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.teacher_id == teacher.id)).all())
        assert logs
        assert any(log.event_type == EngagementEventType.inbound.value for log in logs)


def test_inbound_unknown_phone_logs_null_teacher(client):
    resp = client.post("/api/whatsapp/webhook", json={"from": "+920000000000", "text": "hello"})
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}

    with SessionLocal() as s:
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.teacher_id.is_(None))).all())
        assert any(log.event_type == EngagementEventType.inbound.value for log in logs)


def test_inbound_stop_command_updates_teacher(client, db, school):
    teacher = Teacher(name="WA Stop Teacher", phone=unique_phone(), school_id=school.id, status="active")
    db.add(teacher)
    db.commit()
    db.refresh(teacher)

    resp = client.post("/api/whatsapp/webhook", json={"from": teacher.phone, "text": "STOP"})
    assert resp.status_code == 200

    with SessionLocal() as s:
        updated = s.get(Teacher, teacher.id)
        assert updated.status == "opted_out"
        logs = list(s.scalars(select(EngagementLog).where(EngagementLog.teacher_id == teacher.id)).all())
        assert any(log.event_type == EngagementEventType.opted_out.value for log in logs)
