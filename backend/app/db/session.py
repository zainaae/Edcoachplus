from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)


@event.listens_for(engine, "connect")
def set_statement_timeout(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
    # Postgres only: enforce statement timeout to avoid runaway queries.
    cursor = dbapi_connection.cursor()
    cursor.execute(f"SET statement_timeout = {settings.db_statement_timeout_ms}")
    cursor.close()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

