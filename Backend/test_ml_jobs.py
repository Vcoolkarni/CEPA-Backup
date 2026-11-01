import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
sys.modules.pop("ml_jobs", None)
import ml_jobs as jobs
import ml_results as results
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials


class FakeResult:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class Row(SimpleNamespace):
    @property
    def _mapping(self):
        return vars(self)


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


def bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


class MLJobsTests(unittest.TestCase):
    def test_worker_auth_requires_configured_matching_token(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(HTTPException) as missing:
                jobs.require_worker_token(bearer("anything"))
            self.assertEqual(missing.exception.status_code, 401)

        with patch.dict(os.environ, {"ONIONAI_WORKER_TOKEN": "worker-secret"}, clear=False):
            with self.assertRaises(HTTPException) as wrong:
                jobs.require_worker_token(bearer("wrong"))
            self.assertEqual(wrong.exception.status_code, 401)
            self.assertIsNone(jobs.require_worker_token(bearer("worker-secret")))

    def test_user_creates_job_for_owned_batch(self):
        db = FakeDB([
            Row(batch_id="batch-1", image_path="/storage/images/a.jpg"),
            None,
            Row(job_id="job-1", batch_id="batch-1", status="pending"),
        ])
        response = jobs.create_ml_job(jobs.CreateMLJobRequest(batch_id="batch-1"), db, 7)
        self.assertEqual(response["status"], "pending")
        self.assertEqual(db.queries[0][1]["user_id"], 7)
        self.assertEqual(db.commits, 1)

    def test_user_cannot_create_or_read_other_users_job(self):
        create_db = FakeDB([None])
        with self.assertRaises(HTTPException) as create_denied:
            jobs.create_ml_job(jobs.CreateMLJobRequest(batch_id="batch-2"), create_db, 7)
        self.assertEqual(create_denied.exception.status_code, 404)

        read_db = FakeDB([None])
        with self.assertRaises(HTTPException) as read_denied:
            jobs.get_ml_job("job-1", read_db, 8)
        self.assertEqual(read_denied.exception.status_code, 404)
        self.assertEqual(read_db.queries[0][1]["user_id"], 8)

    def test_duplicate_active_job_is_returned(self):
        existing = Row(job_id="existing", batch_id="batch-1", status="processing")
        db = FakeDB([Row(batch_id="batch-1", image_path="/storage/images/a.jpg"), existing])
        self.assertEqual(
            jobs.create_ml_job(jobs.CreateMLJobRequest(batch_id="batch-1"), db, 7),
            vars(existing),
        )
        self.assertEqual(len(db.queries), 2)

    def test_claim_is_atomic_and_increments_attempts(self):
        claimed = Row(job_id="job-1", batch_id="batch-1", attempts=2)
        db = FakeDB([None, None, claimed, Row(image_path="/storage/images/a.jpg")])
        response = jobs.claim_next_ml_job("worker-a", db)
        self.assertEqual(response["attempts"], 2)
        self.assertIn("FOR UPDATE OF j SKIP LOCKED", db.queries[2][0])
        self.assertIn("attempts = jobs.attempts + 1", db.queries[2][0])
        self.assertEqual(db.commits, 1)
    def test_pending_job_without_image_path_is_not_claimed(self):
        db = FakeDB([None, None, None])
        response = jobs.claim_next_ml_job("worker-a", db)
        claim_sql = db.queries[2][0]

        self.assertEqual(response, {"job": None})
        self.assertIn("JOIN batches AS b ON b.batch_id = j.batch_id", claim_sql)
        self.assertIn("b.image_path IS NOT NULL", claim_sql)
        self.assertIn("b.image_path <> ''", claim_sql)
        self.assertIn("FOR UPDATE OF j SKIP LOCKED", claim_sql)

    def test_second_worker_cannot_claim_processing_job(self):
        db = FakeDB([None, None, None])
        self.assertEqual(jobs.claim_next_ml_job("worker-b", db), {"job": None})
        self.assertEqual(db.commits, 1)

    def test_completion_requires_claiming_worker(self):
        denied_db = FakeDB([None])
        with self.assertRaises(HTTPException) as denied:
            jobs.complete_ml_job("job-1", jobs.WorkerRequest(worker_id="wrong"), denied_db)
        self.assertEqual(denied.exception.status_code, 409)
        self.assertEqual(denied_db.rollbacks, 1)

        db = FakeDB([Row(job_id="job-1", batch_id="batch-1", status="completed")])
        response = jobs.complete_ml_job("job-1", jobs.WorkerRequest(worker_id="worker-a"), db)
        self.assertEqual(response["status"], "completed")
        self.assertEqual(db.commits, 1)

    def test_failure_retries_until_max_attempts(self):
        for expected_status, attempts in (("pending", 2), ("failed", 3)):
            with self.subTest(expected_status=expected_status):
                db = FakeDB([Row(job_id="job-1", batch_id="batch-1", status=expected_status, attempts=attempts)])
                response = jobs.fail_ml_job(
                    "job-1",
                    jobs.WorkerFailureRequest(worker_id="worker-a", error="inference failed"),
                    db,
                )
                self.assertEqual(response["status"], expected_status)
                self.assertEqual(db.queries[0][1]["max_attempts"], 3)

    def test_stale_recovery_runs_before_claim(self):
        db = FakeDB([None, None, None])
        jobs.claim_next_ml_job("worker-a", db)
        self.assertIn("status = 'failed'", db.queries[0][0])
        self.assertIn("status = 'pending'", db.queries[1][0])
        self.assertEqual(db.queries[0][1]["minutes"], jobs.STALE_JOB_MINUTES)

    def test_image_serving_stays_under_storage_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_dir = Path(temp_dir) / "images"
            image_dir.mkdir()
            image = image_dir / "safe.jpg"
            image.write_bytes(b"jpeg")

            with patch.object(jobs, "IMAGE_STORAGE_DIR", image_dir):
                db = FakeDB([Row(batch_id="batch-1", image_path="/storage/images/safe.jpg")])
                response = jobs.get_ml_job_image("job-1", db)
                self.assertEqual(Path(response.path), image.resolve())

                unsafe_db = FakeDB([Row(batch_id="batch-1", image_path="/storage/images/../../secret.jpg")])
                with self.assertRaises(HTTPException) as unsafe:
                    jobs.get_ml_job_image("job-2", unsafe_db)
                self.assertEqual(unsafe.exception.status_code, 404)


    def test_worker_can_submit_result_for_claimed_job(self):
        result = {"success": True, "status": "assessable"}
        claimed = Row(job_id="job-1", batch_id="batch-1", status="processing", worker_id="worker-a", batch_db_id=42)
        completed = Row(job_id="job-1", batch_id="batch-1", status="completed")
        db = FakeDB([claimed, completed])

        with patch.object(jobs, "persist_ml_result") as persist:
            response = jobs.submit_ml_job_result(
                "job-1", jobs.WorkerMLResultRequest(batch_id="batch-1", result=result), "worker-a", db
            )

        persist.assert_called_once_with(db, 42, result)
        self.assertEqual(result, {"success": True, "status": "assessable"})
        self.assertEqual(response, vars(completed))
        self.assertEqual(db.commits, 1)
        self.assertEqual(db.rollbacks, 0)

    def test_wrong_worker_cannot_submit_result(self):
        claimed = Row(job_id="job-1", batch_id="batch-1", status="processing", worker_id="worker-a", batch_db_id=42)
        db = FakeDB([claimed])
        payload = jobs.WorkerMLResultRequest(batch_id="batch-1", result={"success": True})

        with patch.object(jobs, "persist_ml_result") as persist:
            with self.assertRaises(HTTPException) as denied:
                jobs.submit_ml_job_result("job-1", payload, "worker-b", db)

        self.assertEqual(denied.exception.status_code, 409)
        persist.assert_not_called()
        self.assertEqual(db.rollbacks, 1)

    def test_mismatched_outer_batch_id_is_rejected(self):
        claimed = Row(job_id="job-1", batch_id="batch-1", status="processing", worker_id="worker-a", batch_db_id=42)
        db = FakeDB([claimed])
        payload = jobs.WorkerMLResultRequest(batch_id="batch-2", result={"success": True})

        with patch.object(jobs, "persist_ml_result") as persist:
            with self.assertRaises(HTTPException) as rejected:
                jobs.submit_ml_job_result("job-1", payload, "worker-a", db)

        self.assertEqual(rejected.exception.status_code, 400)
        persist.assert_not_called()
        self.assertEqual(db.rollbacks, 1)

    def test_completed_job_rejects_another_result(self):
        completed = Row(job_id="job-1", batch_id="batch-1", status="completed", worker_id="worker-a", batch_db_id=42)
        db = FakeDB([completed])
        payload = jobs.WorkerMLResultRequest(batch_id="batch-1", result={"success": True})

        with patch.object(jobs, "persist_ml_result") as persist:
            with self.assertRaises(HTTPException) as rejected:
                jobs.submit_ml_job_result("job-1", payload, "worker-a", db)

        self.assertEqual(rejected.exception.status_code, 409)
        persist.assert_not_called()
        self.assertEqual(db.rollbacks, 1)

    def test_result_persistence_failure_does_not_complete_job(self):
        claimed = Row(job_id="job-1", batch_id="batch-1", status="processing", worker_id="worker-a", batch_db_id=42)
        db = FakeDB([claimed])
        payload = jobs.WorkerMLResultRequest(batch_id="batch-1", result={"success": True})

        with patch.object(jobs, "persist_ml_result", side_effect=RuntimeError("database error")):
            with self.assertRaises(HTTPException) as failed:
                jobs.submit_ml_job_result("job-1", payload, "worker-a", db)

        self.assertEqual(failed.exception.status_code, 500)
        self.assertEqual(len(db.queries), 1)
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 1)

    def test_existing_user_ml_results_endpoint_is_unchanged(self):
        result = {"success": True, "status": "assessable", "onions": []}
        db = FakeDB([Row(id=42)])
        payload = results.MLResultRequest(batch_id="batch-1", result=result)

        with patch.object(results, "persist_ml_result") as persist:
            response = results.save_ml_result(payload, db, 7)

        persist.assert_called_once_with(db, 42, result)
        self.assertEqual(db.queries[0][1], {"batch_id": "batch-1", "user_id": 7})
        self.assertEqual(db.commits, 1)
        self.assertEqual(response, {
            "message": "ML result saved successfully",
            "batch_id": "batch-1",
            "normalized": True,
        })
if __name__ == "__main__":
    unittest.main()

