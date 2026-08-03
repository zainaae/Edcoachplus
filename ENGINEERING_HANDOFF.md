## EdCoach+ Engineering Handoff (PRD v2.0 → MVP build)

### Product loop (MVP)
- **Admin** uploads curriculum CSV → topics created (default `content_missing`)
- **Admin/Content** uploads video(s) → approve → link **primary** video to topic
- **Admin** authors 3–5 MCQs for the topic (options limited for WhatsApp List Messages)
- **Scheduler** creates per-teacher `ScheduledJob` rows and sends WhatsApp **template** video messages
- **Webhooks** record delivery/read events as `EngagementLog`
- **MCQ** delivered in WhatsApp as **List Messages** (row-id based answers) + score response
- **Dashboard** shows read rate, completion rate, average scores + health (failed sends, opt-outs)

### Critical WhatsApp constraints (must-haves)
- **No video playback tracking** at MVP: only **delivery/read receipts**.
- **24-hour session window**:
  - Initial content send = **template**
  - MCQ intro + MCQ question list messages = **templates** (safe even if session expired)
  - Score message can be session (if within window) otherwise use `SCORE_RESULT_TEMPLATE`
- **Opt-out compliance**: inbound `STOP` must immediately mark teacher `opted_out` and stop all future sends.
- **Batching** for large cohorts: stagger business-initiated sends (e.g. 50/min over 2h).

### Tech stack (locked for MVP)
- Frontend: React 18 + Vite + Tailwind
- Backend: Python 3.11 + FastAPI
- DB: PostgreSQL 15 + SQLAlchemy 2 + Alembic
- Jobs: Celery 5 + Redis 7
- WhatsApp: BSP gateway (target 360dialog)

### Data model (implemented in `backend/app/models/models.py`)
Core entities:
- `School`, `User`, `Teacher`, `Curriculum`, `Topic`
- `ContentItem` reusable across topics via `TopicContentItem` junction (many-to-many)
- `Assessment` (one per topic) with `questions` JSONB
- `AssessmentResponse` (one row per teacher attempt)
- `EngagementLog` event stream (sent/read/completed/opted_out/failed/etc.)
- `ScheduledJob` auditable queue state

### API surfaces (MVP)
Dashboard (RBAC):
- `POST /api/auth/login`, `GET /api/auth/me`
- `GET/POST /api/schools` (super-admin create; school-admin read own school)
- `GET/POST /api/teachers` (scoped)

WhatsApp webhooks:
- `GET /api/whatsapp/webhook` (verification)
- `POST /api/whatsapp/webhook` (ACK immediately; process async in Celery)

Next endpoints to implement (core MVP):
- Curriculum upload + validation: `POST /api/curricula/{id}/topics:import_csv`
- Topic linking: `POST /api/topics/{id}/content-links`
- Assessments CRUD: `POST /api/topics/{id}/assessment`
- Analytics: school-scoped summary cards + tables + CSV exports
- Super-admin delivery health + network rollups

### Scheduling + idempotency
Source of truth:
- `ScheduledJob` rows in Postgres, unique on `(topic_id, teacher_id, job_type)` to prevent duplicates.

Jobs:
- Nightly scheduler calculates upcoming topics (teach date - lead days) and inserts jobs.
- Sender task claims `ScheduledJob.pending` and attempts BSP send.
- Recovery task re-enqueues `pending` jobs past `scheduled_at`.

### MCQ list-message row IDs (recommended encoding)
Use stable row IDs to avoid text parsing:
- `mcq:{assessment_id}:{question_index}:{option_index}`

On inbound list reply:
- Parse row ID → find assessment session → store answer → send next question or score.

Fallback (teacher types):
- Normalize `A/B/C/D` or `1/2/3/4`, two invalid attempts then skip.
- Timeout at 6h: mark attempt `timed_out`, score = `null`.

### PDPA (Pakistan) basics to bake in early
- Collect and store **minimum PII**: teacher phone + name.
- Purpose limitation: only PD delivery + engagement reporting.
- Data retention: engagement logs 3 years; PII while school active + 1 year.
- Deletion/opt-out: provide operational path (STOP + admin request) and audit it.
- Encrypt at rest (RDS) + TLS in transit; restrict exports by role.

### What is already scaffolded in this repo
- Postgres schema + Alembic migration: `backend/alembic/versions/0001_initial.py`
- Minimal FastAPI app + JWT login stubs
- Celery + Redis wiring + scheduler/send task stubs
- WhatsApp webhook endpoint that ACKs then queues async processing
- React dashboard skeleton with login + schools list

### What you must fill next (to become “real product”)
- Implement 360dialog gateway + webhook signature validation
- Implement curriculum CSV importer with full validation rules
- Implement topic linking + MCQ authoring UI (enforce WhatsApp char limits)
- Implement MCQ state machine (per teacher per topic) + List Message templates
- Implement aggregation queries + dashboard pages + exports + PDF report
- Implement email digest pipeline (weekly)

