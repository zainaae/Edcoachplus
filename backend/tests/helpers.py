"""Shared helpers for the EdCoach+ backend test suite."""

import uuid

from app.core.security import create_access_token, hash_password
from app.models.models import School, User

DEFAULT_PASSWORD = "password123"


def unique_phone() -> str:
    return f"+92{uuid.uuid4().hex[:9]}"


def make_user(db, *, role="school_admin", school_id=None, is_active=True, email=None, password=DEFAULT_PASSWORD):
    user = User(
        name="Test User",
        email=email or f"user.{uuid.uuid4().hex}@example.com",
        role=role,
        school_id=school_id,
        password_hash=hash_password(password),
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def make_school(db, *, name=None):
    school = School(
        name=name or f"School {uuid.uuid4().hex[:8]}",
        city="Testville",
        board_type="federal",
        timezone="Asia/Karachi",
        status="active",
    )
    db.add(school)
    db.commit()
    db.refresh(school)
    return school


def token_for(user) -> str:
    return create_access_token(str(user.id), extra={"role": user.role, "school_id": user.school_id})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
