## EdCoach+ backend (FastAPI)

### Prereqs
- Python 3.10+
- Docker Desktop (for Postgres + Redis)

### Local dev
Start dependencies:

```bash
docker compose up -d
```

Create a virtualenv and install deps:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run migrations:

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

Run API:

```bash
uvicorn app.main:app --reload --port 8001
```

Run worker (separate terminal):

```bash
celery -A app.celery_app.celery_app worker -l INFO -P solo
```

Run beat (optional, separate terminal):

```bash
celery -A app.celery_app.celery_app beat -l INFO
```

### Run tests
```bash
pytest
```

### Security and operational notes
- Access token TTL is capped at 15 minutes.
- Refresh token TTL is capped at 7 days.
- CORS uses an explicit allow-list (`EDCOACH_CORS_ALLOW_ORIGINS`).
- Request body size is capped (`EDCOACH_BODY_SIZE_LIMIT_BYTES`).
- Basic API and auth rate limits are enabled in-app.
- `/health` returns `503` if DB/Redis checks are degraded.

