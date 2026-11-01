# Backend

`Backend/main.py` creates the FastAPI app and registers `ml_results.py`,
`ml_jobs.py`, `batch_history.py`, and `suggestions.py`. `auth.py` handles
username/password JWT auth; `database.py` uses SQLAlchemy/psycopg 3 from
`DATABASE_URL`. `image_store.py` supports database-backed image bytes for the
planned Render Free demo. `GET /health` checks DB and image table availability.

Implemented endpoints include registration/login; owned batch CRUD/read,
image upload, onions/defects/summary, ML result retrieval, ML job create/status,
worker claim/image/result/fail/complete, batch history delete, and suggestion
generation. The existing user-facing `POST /api/ml/results` remains distinct
from worker-authenticated `POST /api/ml/jobs/{job_id}/result`. Read actual
Pydantic models and tests before changing payload contracts.

User endpoints require JWT and batch ownership. Worker endpoints require
`ONIONAI_WORKER_TOKEN` and use constant-time comparison; result submission
also checks `X-Worker-ID`. The claim query uses PostgreSQL `FOR UPDATE SKIP
LOCKED` and retries stale jobs. A worker result is persisted with job
completion in one transaction. Do not expose secrets or raw filesystem paths.

Start locally only against an intentionally selected DB:
`python -m uvicorn main:app --host 127.0.0.1 --port 8000`. See
`Backend/NEON_RENDER_SETUP.md` for ordered migrations and hosted configuration.
