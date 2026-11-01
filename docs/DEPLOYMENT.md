# Deployment status and runbook

Selected architecture: Render Free **web service** for FastAPI, Neon Free
PostgreSQL, RTX laptop for OnionAI worker, Android APK for Flutter. No Render
service or repository push has been verified. `Backend/NEON_RENDER_SETUP.md`
is authoritative; `Backend/RENDER_DEPLOYMENT.md` is historical and superseded.

Render build: `pip install -r requirements.txt`; start:
`uvicorn main:app --host 0.0.0.0 --port $PORT`; health `/health`. Runtime
environment needs Neon **pooled** `DATABASE_URL`, random `JWT_SECRET_KEY`,
separate `ONIONAI_WORKER_TOKEN`, and `CEPA_IMAGE_STORAGE=database`. The worker
needs the actual service HTTPS URL and matching token. Flutter needs a fresh
APK compiled with that actual URL. Render Free cold starts and ephemeral files
remain demo limitations. Do not deploy until migration, secrets, private Git
content and phone/worker verification gates are approved.
