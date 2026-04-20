from __future__ import annotations

from sqlalchemy import text

from app.db.session import SessionLocal


def check_database() -> bool:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False


def check_redis() -> bool:
    try:
        from app.token_store import blocklist

        return blocklist.is_redis_healthy()
    except Exception:  # noqa: BLE001
        return False

