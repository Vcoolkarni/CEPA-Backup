import asyncio
from io import BytesIO
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from fastapi import HTTPException, UploadFile

import image_store
import main
import ml_jobs


class Result:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeDB:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.queries = []
        self.commits = 0

    def execute(self, statement, params=None):
        self.queries.append((str(statement), params or {}))
        return Result(next(self.rows, None))

    def commit(self):
        self.commits += 1


class ImageStoreTests(unittest.TestCase):
    def test_invalid_storage_mode_is_rejected(self):
        with patch.dict(os.environ, {"CEPA_IMAGE_STORAGE": "unknown"}):
            with self.assertRaisesRegex(RuntimeError, "CEPA_IMAGE_STORAGE"):
                image_store.image_storage_mode()

    def test_render_requires_explicit_storage_choice(self):
        with patch.dict(os.environ, {"RENDER": "true"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "set explicitly"):
                image_store.image_storage_mode()

    def test_database_mode_upload_stores_original_bytes_transactionally(self):
        original = b"\xff\xd8original-image-bytes\xff\xd9"
        db = FakeDB([SimpleNamespace(id=12), None, None])
        upload = UploadFile(filename="onion.jpg", file=BytesIO(original),
                            headers={"content-type": "image/jpeg"})
        with patch.dict(os.environ, {"CEPA_IMAGE_STORAGE": "database"}):
            result = asyncio.run(main.upload_batch_image("batch-1", upload, db, 7))
        self.assertEqual(db.queries[0][1]["user_id"], 7)
        self.assertIn("INSERT INTO batch_images", db.queries[1][0])
        self.assertEqual(db.queries[1][1]["image_bytes"], original)
        self.assertEqual(db.queries[1][1]["batch_id"], "batch-1")
        self.assertEqual(db.queries[2][1]["image_path"], result["image_path"])
        self.assertEqual(db.commits, 1)

    def test_worker_download_reads_database_bytes_not_filesystem(self):
        original = b"\xff\xd8image\xff\xd9"
        db = FakeDB([
            SimpleNamespace(batch_id="batch-1", image_path="/storage/images/a.jpg"),
            SimpleNamespace(image_bytes=original, content_type="image/jpeg"),
        ])
        with patch.dict(os.environ, {"CEPA_IMAGE_STORAGE": "database"}):
            response = ml_jobs.get_ml_job_image("job-1", db)
        self.assertEqual(response.body, original)
        self.assertEqual(response.media_type, "image/jpeg")
        self.assertEqual(db.queries[1][1]["batch_id"], "batch-1")

    def test_missing_database_image_is_not_silently_served_from_disk(self):
        db = FakeDB([
            SimpleNamespace(batch_id="batch-1", image_path="/storage/images/a.jpg"),
            None,
        ])
        with patch.dict(os.environ, {"CEPA_IMAGE_STORAGE": "database"}):
            with self.assertRaises(HTTPException) as missing:
                ml_jobs.get_ml_job_image("job-1", db)
        self.assertEqual(missing.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
