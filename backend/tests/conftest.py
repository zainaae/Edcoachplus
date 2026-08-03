"""Shared fixtures for the EdCoach+ backend test suite.

The test suite runs against the REAL PostgreSQL, on a dedicated
`edcoach_test` database that is dropped, recreated and migrated via
`alembic upgrade head` for every pytest session. No mocking of the DB.

DATABASE_URL must be pointed at edcoach_test BEFORE any app module is
imported, so it is set here at the very top, before any `from app...`
import. Celery is switched to eager mode so `.delay()` executes inline.
"""

import os
import subprocess
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "postgresql+psycopg://edcoach:edcoach@127.0.0.1:5432/edcoach_test"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"
os.environ["CELERY_TASK_EAGER_PROPAGATES"] = "true"

import psycopg  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.celery_app import celery_app  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402

from helpers import make_school, make_user, token_for  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_DB_NAME = "edcoach_test"
PG_ADMIN_DSN = "host=127.0.0.1 port=5432 user=edcoach password=edcoach dbname=postgres"


celery_app.conf.task_always_eager = True
celery_app.conf.task_eager_propagates = True
celery_app.set_default()


def _run_sql(sql: str) -> None:
    with psycopg.connect(PG_ADMIN_DSN) as conn:
        conn.autocommit = True
        conn.execute(sql)


def _drop_test_db() -> None:
    _run_sql(
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
        f"WHERE datname = '{TEST_DB_NAME}' AND pid <> pg_backend_pid()"
    )
    _run_sql(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")


@pytest.fixture(scope="session", autouse=True)
def _edcoach_test_db():
    _drop_test_db()
    _run_sql(f"CREATE DATABASE {TEST_DB_NAME}")
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"alembic upgrade failed:\n{proc.stdout}\n{proc.stderr}"
    yield
    _drop_test_db()


@pytest.fixture(scope="session")
def client(_edcoach_test_db):
    return TestClient(app)


@pytest.fixture()
def db(_edcoach_test_db):
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def super_admin(db):
    return make_user(db, role="super_admin")


@pytest.fixture()
def super_admin_token(super_admin):
    return token_for(super_admin)


@pytest.fixture()
def school(db):
    return make_school(db)


@pytest.fixture()
def school_admin(db, school):
    return make_user(db, role="school_admin", school_id=school.id)


@pytest.fixture()
def school_admin_token(school_admin):
    return token_for(school_admin)
