# PostgreSQL schema and storage

Neon PostgreSQL Free is the chosen **fresh** database; no Hostinger recovery.
`Backend/migrations/000_initial_schema.sql` creates users, batches, onions,
defects and ML jobs. `001_batch_images.sql` adds original image bytes keyed
by batch ID. Apply in order to a new empty schema. The fresh smoke runner
refuses existing public relations; it creates sample rows and must run only
on a disposable test database. See `Backend/NEON_RENDER_SETUP.md`.

Foreign-key cascades tie onions, defects, jobs, and stored image bytes to a
batch; user-owned history deletion is implemented in `batch_history.py`.
`batches.ml_result` stores the raw ML JSONB. Pooled Neon URL is intended for
runtime; direct URL for migrations. TLS parameters must remain in URLs.

Database-backed images avoid Render Free's ephemeral filesystem but consume
Neon's Postgres storage. One upload may be 10 MB; the 1 GB Free storage is
demo-scale only. Plan external object storage, retention and backups before
production. No live Neon migration or pooled transaction test is claimed.
