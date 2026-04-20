from __future__ import annotations

import os

from sqlalchemy import select

from app.db.enums import UserRole
from app.db.models import School, User
from app.db.session import SessionLocal
from app.security import hash_password


def main() -> None:
    email = os.environ.get("EDCOACH_SEED_ADMIN_EMAIL", "admin@example.com")
    password = os.environ.get("EDCOACH_SEED_ADMIN_PASSWORD", "admin123")

    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            print(f"Seed user already exists: {email}")
            return

        school = School(name="Pilot School", city="Karachi", board_type="Cambridge", timezone="Asia/Karachi")
        db.add(school)
        db.flush()

        user = User(
            name="Super Admin",
            email=email,
            role=UserRole.super_admin,
            password_hash=hash_password(password),
            school_id=None,
        )
        db.add(user)
        db.commit()

        print("Seeded:")
        print(f"- super admin: {email} / {password}")
        print(f"- school: {school.name} (id={school.id})")


if __name__ == "__main__":
    main()

