# EdCoach+ (MVP scaffold)

Teacher micro-learning & development platform delivered via WhatsApp + web dashboard.

## What’s in this repo

- `backend/`: FastAPI API + webhook handlers, PostgreSQL (SQLAlchemy), Alembic migrations, Celery workers + scheduler.
- `frontend/`: React 18 + Vite + Tailwind admin dashboard scaffold.
- `docker-compose.yml`: Local Postgres + Redis.

## Quickstart (local dev)

### 1) Start dependencies

```bash
docker compose up -d
```

### 2) Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Backend runs at `http://127.0.0.1:8000` (docs at `/docs`).

### 3) Worker + scheduler

In two terminals:

```bash
cd backend
.\.venv\Scripts\Activate.ps1
celery -A app.celery_app worker -l info -Q default
```

```bash
cd backend
.\.venv\Scripts\Activate.ps1
celery -A app.celery_app beat -l info
```

### 4) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://127.0.0.1:5173`.

## Testing

### Backend (pytest)

From `backend/`, with Postgres + Redis up (see `docker compose up -d`):

```bash
cd backend
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
python -m pytest tests -q
```

### Frontend (typecheck + build)

```bash
cd frontend
npm run typecheck
npm run build
```

### End-to-end (Playwright)

From `frontend/`, with Docker Postgres/Redis running. The Playwright `webServer`
self-boots the stack (migrate → seed demo data → uvicorn), so no separate
backend process is needed:

```bash
cd frontend
npm run test:e2e
```

## Demo seed data

Creates an idempotent dogfood dataset (school, admins, teachers, curriculum
with topics + content + assessment). From `backend/`, with the schema migrated:

```bash
cd backend
python -m app.scripts.seed_demo
```

Demo logins:

- Super admin: `admin@example.com` / `admin`
- School admin: `school.admin@example.com` / `admin`

## CI

`.github/workflows/ci.yml` runs on push and pull requests: backend pytest
against Postgres 15 + Redis 7 services, frontend typecheck + build, and
Playwright end-to-end tests (report artifacts uploaded on failure).

## Production

- `backend/Dockerfile`: minimal production image (Python 3.11-slim) running the
  FastAPI app via uvicorn on port 8000; the image includes `alembic/` so
  migrations can be run in production.

## Next steps

- Fill in the WhatsApp BSP adapter in `backend/app/whatsapp/` (360dialog first).
- Add real UI flows (onboarding, curriculum upload, linking, analytics).
- Deploy to AWS (RDS + ElastiCache + EC2) and configure webhook URL at the BSP.

