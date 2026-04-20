## EdCoach+ (ship-ready scaffold)

This folder contains a production-hardened scaffold aligned to the PRD:
- `backend/`: FastAPI + SQLAlchemy + Alembic + Celery/Redis with auth hardening, security headers, health checks, rate limits, and structured error handling.
- `dashboard/`: React + Tailwind + Vite with API envelope handling and runtime error boundaries.

### Run locally (recommended)
1) Start Docker Desktop.
2) Start Postgres + Redis:

```bash
docker compose up -d
```

3) Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic revision --autogenerate -m "init"
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8001
```

4) Dashboard:

```bash
cd dashboard
npm install
npm run dev
```

Login (after seeding):
- email: `admin@example.com`
- password: `admin123`

### Quick verification
```bash
cd backend
pytest
```

### API smoke checks
- Health: `GET http://localhost:8001/health`
- Login: `POST http://localhost:8001/api/auth/login`
- Protected schools list: `GET http://localhost:8001/api/schools?page=1&page_size=20`

