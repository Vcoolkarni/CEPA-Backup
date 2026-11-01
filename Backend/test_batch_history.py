import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
sys.modules.pop("batch_history", None)

from fastapi import HTTPException

from auth import get_current_user
import batch_history


class FakeResult:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeDB:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.queries = []
        self.commits = 0
        self.rollbacks = 0

    def execute(self, statement, params=None):
        self.queries.append((str(statement), params or {}))
        return FakeResult(next(self.rows, None))

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class BatchHistoryTests(unittest.TestCase):
    def test_owner_deletes_batch_and_related_records(self):
        batch = SimpleNamespace(id=42, image_path=None)
        deleted = SimpleNamespace(batch_id="batch-a")
        db = FakeDB([batch, None, None, None, deleted])

        response = batch_history.delete_batch("batch-a", db, 7)

        self.assertEqual(response, {"batch_id": "batch-a", "status": "deleted"})
        self.assertEqual(db.queries[0][1], {"batch_id": "batch-a", "user_id": 7})
        self.assertIn("DELETE FROM defects", db.queries[1][0])
        self.assertIn("DELETE FROM onions", db.queries[2][0])
        self.assertIn("DELETE FROM ml_jobs", db.queries[3][0])
        self.assertIn("DELETE FROM batches", db.queries[4][0])
        self.assertEqual(db.commits, 1)

    def test_other_user_or_missing_batch_gets_404(self):
        db = FakeDB([None])

        with self.assertRaises(HTTPException) as denied:
            batch_history.delete_batch("batch-a", db, 8)

        self.assertEqual(denied.exception.status_code, 404)
        self.assertEqual(db.queries[0][1]["user_id"], 8)
        self.assertEqual(len(db.queries), 1)
        self.assertEqual(db.commits, 0)

    def test_database_image_is_deleted_with_owned_batch(self):
        batch = SimpleNamespace(id=42, image_path="/storage/images/a.jpg")
        deleted = SimpleNamespace(batch_id="batch-a")
        db = FakeDB([batch, None, None, None, None, deleted])
        with patch.dict(os.environ, {"CEPA_IMAGE_STORAGE": "database"}):
            response = batch_history.delete_batch("batch-a", db, 7)
        self.assertEqual(response["status"], "deleted")
        self.assertIn("DELETE FROM batch_images", db.queries[1][0])
        self.assertEqual(db.queries[1][1], {"batch_id": "batch-a"})
        self.assertEqual(db.commits, 1)

    def test_delete_route_requires_existing_jwt_dependency(self):
        route = next(
            route
            for route in batch_history.router.routes
            if route.path == "/api/batches/{batch_id}"
        )
        dependencies = [item.call for item in route.dependant.dependencies]
        self.assertIn(get_current_user, dependencies)

    def test_image_cleanup_is_confined_to_storage_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            storage = Path(temporary_directory)
            image = storage / "batch.jpg"
            image.write_bytes(b"image")
            outside = storage.parent / "outside.jpg"
            outside.write_bytes(b"outside")
            try:
                with patch.object(batch_history, "IMAGE_STORAGE_DIR", storage):
                    batch_history._remove_batch_image("/storage/images/batch.jpg")
                    batch_history._remove_batch_image(
                        "/storage/images/../../outside.jpg"
                    )
                self.assertFalse(image.exists())
                self.assertTrue(outside.exists())
            finally:
                outside.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
