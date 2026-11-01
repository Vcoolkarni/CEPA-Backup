# Historical Render/Postgres plan — superseded

**Do not follow the Render Postgres database steps below.** The selected demo
architecture is now **Neon PostgreSQL Free + Render Free web service**. Follow
[`NEON_RENDER_SETUP.md`](NEON_RENDER_SETUP.md) for the current connection,
migration, environment-variable, storage, and deployment-preparation steps.
This older plan is retained for historical context only. Nothing has been deployed.

# CEPA existing bulb backend — Render Free preparation

Prepared locally on 1 November 2026. **Nothing has been deployed.** This plan now assumes a NEW EMPTY DEMO DATABASE; it does not attempt to recover Hostinger data. The experimental plant-disease classifier is excluded. This guide is for a short-lived demonstration, not durable production hosting.

## What is ready locally

- FastAPI entry point: `main:app`. Python dependencies are pinned in `requirements.txt`; `.python-version` selects Python 3.14.7. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`. HTTP health path: `/health` (checks database connectivity, requires an explicit image-storage mode on Render, and checks `batch_images` exists in database mode).
- Existing user JWT, worker bearer token, job claiming, result persistence and batch ownership stay in place. No worker or model runs on Render; the RTX laptop worker polls the public HTTPS backend.
- Run `C:\Cepa\onionAI project\onion_worker.py` on the laptop. `Backend/onion_worker.py` is an older duplicate that imports the OnionAI pipeline from outside the backend package; it is **not** the Render start target and should not be used for this deployment.
- `DATABASE_URL` and `JWT_SECRET_KEY` are required environment variables. `ONIONAI_WORKER_TOKEN` is read from the environment and compared in constant time. Keep all three in Render's secret environment settings, never in Git or an APK.
- For Render Free, set `CEPA_IMAGE_STORAGE=database`. Uploaded original bytes go into `batch_images` in the *same transaction* as the batch image path, and the worker image endpoint serves those bytes. The filesystem mode remains available for a host with genuinely persistent storage, but **must not be selected for Render Free**.
- Native Android requests do not require browser CORS. No permissive `Access-Control-Allow-Origin` middleware is installed. A future web frontend needs an explicit origin allowlist, not `*` with JWT traffic.

## Database and migration gate

The source folder contained no original schema migration or `init_db.py`. The selected deployment starts with no users, history, jobs, or photos. No old accounts or inspections will be present.

For a new **empty** demo database, apply `migrations/000_initial_schema.sql` first (users, batches, onions, defects, ml_jobs), then `migrations/001_batch_images.sql` (persistent original image bytes). Both use `CREATE ... IF NOT EXISTS`, so repeating them on the same unchanged schema is intended to be safe; that does **not** make them a general migration tool for an existing or incompatible schema. `001` requires `batches`. Neither has yet been executed against PostgreSQL on this laptop: no `psql`, PostgreSQL server, Docker/Podman, or WSL distribution is installed. The scripts have not been applied to Render. Run the fresh-database smoke command below on a disposable **empty** PostgreSQL database before deployment; it refuses any existing public tables, applies both migrations twice, and tests the real API against PostgreSQL without dropping the database.

```powershell
cd C:\Cepa\Backend
.\.venv\Scripts\python.exe scripts\validate_fresh_postgres.py --prompt
```

The command securely prompts for a NEW EMPTY PostgreSQL connection URL; no URL, password, JWT, or worker token is printed. It leaves the test database intact. If no disposable local PostgreSQL is available, this remains a pre-deployment gate using a separately approved test database, not an assumed success. Do not pass it the selected live demo database because the smoke test creates sample user/job/image rows.

Render's [current Free-tier documentation](https://render.com/docs/free) says Free Postgres is limited to **1 GB**, expires **30 days** after creation, and has **no managed backups**. An expired instance is deleted after a further grace period unless upgraded. Store only short demo data there, export it yourself before expiry, and account for image bytes (the API caps one upload at 10 MB). A paid persistent object store or paid disk is needed for durable image retention; no such service was created or billed here.

## Render setup after approval

1. Put the **Backend source only**, excluding `.venv`, `.env`, test images and secrets, in an approved repository. The current `C:\Cepa` folders are not Git checkouts, so no deployable Git remote is configured. Do not publish private source without approval. See `C:\Cepa\GIT_PREPARATION.md`.
2. Create a Render PostgreSQL instance in the same region/workspace as the web service. For an initial demo use Free only after accepting its expiry/backup limits. Use its **internal** connection URL as the web service's `DATABASE_URL`; keep its external URL only for a trusted migration/backup workstation, with TLS.
3. After the separate PostgreSQL smoke test passes, apply `000_initial_schema.sql` and then `001_batch_images.sql` to the chosen **new empty** Render demo database before app traffic. Use `psql` from a trusted workstation against its external TLS connection (password prompt, not a password in shell history):

   ```powershell
   cd C:\Cepa\Backend
   psql "host=<Render external host> port=5432 dbname=<new demo database> user=<database user> sslmode=require" -v ON_ERROR_STOP=1 -f migrations\000_initial_schema.sql
   psql "host=<Render external host> port=5432 dbname=<new demo database> user=<database user> sslmode=require" -v ON_ERROR_STOP=1 -f migrations\001_batch_images.sql
   ```

   Confirm `users`, `batches`, `onions`, `defects`, `ml_jobs`, and `batch_images` exist. Never place a password in command history or documentation. The Free web service cannot run a paid pre-deploy migration command.
4. Create a **Free Python web service** from the approved Backend-only repository (repository root = backend root), or set root directory `Backend` if an explicitly approved monorepo is used. Use build command `pip install -r requirements.txt`, start command `uvicorn main:app --host 0.0.0.0 --port $PORT`, Python 3.14.7 from `.python-version`, and HTTP health-check path `/health`. Keep automatic deploys **Off** initially. Do not attach a disk or create a Render worker: the laptop runs OnionAI.
5. Set environment variables on the web service: `DATABASE_URL` = Render's **internal** Postgres connection URL (secret), `JWT_SECRET_KEY` = newly generated random secret, `ONIONAI_WORKER_TOKEN` = the same separately generated secret configured on the laptop, and `CEPA_IMAGE_STORAGE=database`. `PORT` and `RENDER` are platform-provided. `CEPA_IMAGE_STORAGE_DIR` is not used in database mode. No CORS origins are configured because the current client is native Android; a future browser client needs a narrowly scoped allowlist.
6. After the service is live, verify `https://<service>.onrender.com/health`, registration/login, an owned batch upload, and a complete worker job. The **public HTTPS URL** becomes `ONIONAI_BACKEND_URL` on the laptop and `CEPA_BACKEND_URL` in the Flutter build. `ONIONAI_WORKER_ID` can stay its stable default. The token must never be printed or embedded in Flutter.
7. Build Android with `flutter build apk --debug --dart-define=CEPA_BACKEND_URL=https://<actual-service>.onrender.com`, then install that exact APK. Rebuilding with a different `--dart-define` switches backends without source edits. Do not use a guessed URL. For an emulator-only local demo use `http://10.0.2.2:8000`; a physical phone needs a reachable laptop LAN address or an approved HTTPS endpoint.

Render Free [spins web services down after idle](https://render.com/docs/free), so first login or upload may face roughly a minute of cold-start delay. CEPA's current Flutter login timeout is 20 seconds and other requests are 30–60 seconds; this **may fail on a cold start**. Before a live demo, open `/health` and wait for it to respond, then use the app. Do not use traffic pings solely to evade the Free-tier idle policy. Free web-service local files are lost on spin-down/redeploy; database image mode avoids that particular failure but not the Free database's own expiry. The [Render health-check guidance](https://render.com/docs/health-checks) accepts 2xx/3xx responses and expects a prompt response.

## Checks performed without deployment

- Backend unit and HTTP integration tests cover auth, batch creation, database-backed image upload, authenticated worker download of exact bytes, history, job authorization/claim/result contracts and deletion behavior.
- The OnionAI worker/pipeline test suite passes; a local bulb-model inference on a validation image returned `completed_without_size` with a real sprout detection. It was **not** a live phone-to-Render run.
- Flutter analyzer/tests and a fresh debug build pass. The current APK was built with `--dart-define=CEPA_BACKEND_URL=http://10.0.2.2:8000` for an **Android emulator only**. It does not point to Render or a reachable phone backend. A build without `CEPA_BACKEND_URL` shows a configuration error on API use rather than silently calling the expired Hostinger IP.
- Firebase initialization and gas sensor paths were not changed. Existing widget tests cover live/offline sensor presentation; no physical sensor or Firebase production reading was observed in this local test.

## Remaining release blockers

- No approved Git repository or deployed Render service exists yet. The new demo database intentionally starts empty; no Hostinger migration is planned.
- The new initial SQL has not been exercised on PostgreSQL; the local HTTP integration uses SQLite for portable auth/upload/download checks, while PostgreSQL-only `FOR UPDATE SKIP LOCKED` claiming is covered by SQL-focused mocks. The fresh-PostgreSQL smoke script is prepared but cannot pass until an isolated empty PostgreSQL instance is available.
- Render Free's expiring database, no backups, ephemeral web filesystem and cold starts make it demo-only. For long-term production retention choose durable database and image storage with an explicit cost/backup decision.
