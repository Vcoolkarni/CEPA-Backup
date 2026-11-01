-- Run only after restoring/creating the existing CEPA schema.
-- Render Free web-service files are ephemeral; this table persists image bytes
-- in PostgreSQL alongside batch/job records for a small, temporary demo.
CREATE TABLE IF NOT EXISTS batch_images (
    batch_id VARCHAR(100) PRIMARY KEY REFERENCES batches(batch_id) ON DELETE CASCADE,
    image_path TEXT NOT NULL,
    content_type VARCHAR(50) NOT NULL,
    image_bytes BYTEA NOT NULL
);
