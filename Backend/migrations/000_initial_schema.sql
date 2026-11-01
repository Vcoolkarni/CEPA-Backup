-- For a BRAND-NEW, EMPTY CEPA demo PostgreSQL database only.
-- Do not use this as a substitute for restoring a production pg_dump.
-- It describes the tables/columns referenced by the current backend source.
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS batches (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    batch_id VARCHAR(100) UNIQUE NOT NULL,
    location TEXT,
    captured_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_onions INTEGER NOT NULL DEFAULT 0,
    grade_a_count INTEGER NOT NULL DEFAULT 0,
    urs_count INTEGER NOT NULL DEFAULT 0,
    reject_count INTEGER NOT NULL DEFAULT 0,
    image_path TEXT,
    ml_result JSONB
);

CREATE TABLE IF NOT EXISTS onions (
    id SERIAL PRIMARY KEY,
    batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    diameter_mm DOUBLE PRECISION,
    undersized BOOLEAN NOT NULL DEFAULT FALSE,
    grade VARCHAR(30),
    confidence DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS defects (
    id SERIAL PRIMARY KEY,
    onion_id INTEGER NOT NULL REFERENCES onions(id) ON DELETE CASCADE,
    defect_type VARCHAR(100) NOT NULL,
    confidence DOUBLE PRECISION,
    severity TEXT
);

CREATE TABLE IF NOT EXISTS ml_jobs (
    id SERIAL PRIMARY KEY,
    job_id VARCHAR(100) UNIQUE NOT NULL,
    batch_id VARCHAR(100) NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    worker_id VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    claimed_at TIMESTAMP,
    completed_at TIMESTAMP,
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_batches_user_captured ON batches(user_id, captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_ml_jobs_status_created ON ml_jobs(status, created_at, id);
