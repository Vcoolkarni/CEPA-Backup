# CEPA demo: Neon PostgreSQL Free + Render Free

Local preparation only. No Neon or Render resource has been created, no migration
has been applied to a live database, and no deployment has been made. This is a
fresh, empty demo database: old Hostinger users, history, jobs, and images are
not migrated. The plant-disease research project is excluded.

## Database connections and TLS

Create a Neon Free project in a region near the intended Render web service.
In the Neon Console, choose the intended branch, database, and role, then open
**Connect**. Copy both URLs from that modal:

- **Pooled** (pooling enabled, hostname contains `-pooler`): use as Render's
  `DATABASE_URL` for the running FastAPI service.
- **Direct** (pooling disabled): use for the empty-database smoke test, schema
  migrations, administration, and backups. Never use the pooled URL to apply
  the schema. Keep both URLs private; each includes a database password.

Preserve Neon's URL query parameters, including `sslmode=require` (and
`channel_binding=require` if present). The smoke runner rejects a Neon URL
without TLS and rejects a pooled URL for migrations. The backend's SQLAlchemy
URL conversion preserves these parameters and uses psycopg 3 with
`pool_pre_ping=True`. Neon uses transaction-mode PgBouncer on pooled URLs;
CEPA's request-scoped SQL and database transactions are expected to work, but
this remains **unverified against Neon** until the optional pooled smoke test
passes. Do not assume session-level PostgreSQL features work through the pooler.

References: [Neon connection setup](https://neon.com/docs/connect/connect-from-any-app),
[Neon pooling](https://neon.com/docs/connect/connection-pooling), and
[Neon TLS](https://neon.com/docs/connect/connect-securely).

## Migrations and disposable smoke test

The correct order is `migrations/000_initial_schema.sql`, then
`migrations/001_batch_images.sql`. Migration 001 depends on `batches` from 000.
Both files use `IF NOT EXISTS`, so the smoke runner applies the pair twice and
verifies the six required tables. This verifies repeatability on the same fresh
schema, **not** general upgrade compatibility with arbitrary existing schemas.

Use a separate, disposable **empty** Neon database/branch for the smoke test.
It creates sample user, batch, image, and job data and deliberately leaves the
database intact. The script checks for any relation in `public` before writing;
it refuses a non-empty schema. Never point it at the selected live demo DB.
It does not display connection strings or credentials, including on errors.

On this laptop, `C:\Cepa\Backend\.venv\Scripts\python.exe` is the local
interpreter. In a private PowerShell session, set `CEPA_TEST_DATABASE_URL` to
the **direct** URL and, preferably, `CEPA_TEST_POOLED_DATABASE_URL` to the
**matching pooled** URL. Then run:

```powershell
cd C:\Cepa\Backend
.\.venv\Scripts\python.exe scripts\validate_fresh_postgres.py
```

Avoid pasting a real URL into chat, command-line arguments, committed files,
or shell history. Alternatively omit the environment variables and use
`--prompt` for hidden direct-URL and optional pooled-URL input. The direct URL is used for the emptiness
gate and migrations, while the pooled URL (when supplied) runs the actual API
smoke: registration, login, batch creation, image upload, atomic worker claim,
image download, result submission/retrieval, and history. If pooled is omitted,
the API smoke uses direct and does **not** establish pooled compatibility.

After the disposable test passes, create/select a *different* empty demo
database. Apply 000 then 001 to that database using a **direct** connection.
Neon's SQL Editor is an option if local `psql` is unavailable; run each file in
order and verify `users`, `batches`, `onions`, `defects`, `ml_jobs`, and
`batch_images`. Do not run the smoke script on this database. No local
PostgreSQL server, `psql`, Docker/Podman, or WSL instance was found during
preparation, so the real PostgreSQL migration gate is still pending.

## Render Free web-service configuration

After explicit approval to publish and deploy, make an approved repository
containing the Backend source only, or use `Backend` as the root directory in
an approved monorepo. The current project folders have no deployable Git
remote. Exclude `.env`, virtual environments, model weights, datasets, images,
and credentials. Keep automatic deploys off initially.

| Setting | Value |
| --- | --- |
| Service | Python web service, **Free** instance |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Python version | `.python-version` (`3.14.7`) |
| Health-check path | `/health` |
| `DATABASE_URL` | **Pooled Neon URL**, secret, copied from Connect modal |
| `JWT_SECRET_KEY` | New strong random secret, not reused as worker token |
| `ONIONAI_WORKER_TOKEN` | Separate strong secret; same value on laptop worker |
| `CEPA_IMAGE_STORAGE` | `database` for ephemeral Render Free filesystem |

Render provides `PORT` itself. Do not put the Neon direct URL, JWT key, or
worker token in Git, APKs, or build logs. Use the Render Dashboard's
Environment settings for secrets. `CEPA_IMAGE_STORAGE_DIR` is unused in
database mode. Android native requests do not require browser CORS; no broad
CORS policy is needed. A future browser client would require an explicit
origin allowlist. The RTX laptop worker remains separate from Render.

Only after the service has an **actual** HTTPS URL: set
`ONIONAI_BACKEND_URL=https://<actual-service>.onrender.com` on the laptop,
retain its `ONIONAI_WORKER_ID`, and build Flutter with
`--dart-define=CEPA_BACKEND_URL=https://<actual-service>.onrender.com`.
Never guess or bake a token into Flutter. Check `/health`, then perform one
owned phone upload and complete worker job before calling the demo ready.

References: [Render environment variables](https://render.com/docs/configure-environment-variables),
[Render Free limits](https://render.com/docs/free), and
[Render health checks](https://render.com/docs/health-checks).

## Image capacity and Free-tier limits

`CEPA_IMAGE_STORAGE=database` stores **original uploaded image bytes** in
`batch_images BYTEA`. The API permits up to 10 MB per image. Neon's current
Free Postgres allowance is **1 GB per project**, shared with all tables,
indexes, and overhead. Even in an unrealistic zero-overhead calculation, only
about 100 maximum-size images fit. Real capacity will be lower. This is a
short-demo solution, not scalable image storage. Monitor database size and
make a later, explicitly approved object-storage/retention plan before wider
use. Neon's separate Object Storage allowance is **not integrated** with this
backend and must not be counted as available for uploaded images.

Render Free local files are ephemeral; filesystem image mode would lose
uploads on restart/redeploy. Free web services also spin down after idle, so
warm `/health` before a live demo and allow for cold-start delays. Monitor
Neon's current Free usage and backup/retention policies in the console; do
not rely on either free service as durable production storage. No paid storage
or hosting resource is authorized here.

Reference: [Neon pricing and Free allowances](https://neon.com/pricing).

## Remaining manual gates

1. Create the Neon Free project and a **disposable empty test database/branch**;
   privately obtain its direct and pooled URLs.
2. Run the fresh-PostgreSQL smoke test with both URLs and confirm it passes.
3. Choose a separate empty demo database; apply 000 then 001 over a direct
   connection and verify the required tables.
4. Approve a repository/publishing plan and deploy the Backend to Render Free
   with the environment variables above; this has **not** happened.
5. Verify the actual HTTPS health endpoint, laptop worker round-trip, and
   phone flow; build the physical-phone APK with that actual backend URL.
