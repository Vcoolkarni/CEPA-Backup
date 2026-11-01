"""Local HTTP integration of auth, image persistence, worker download, history.

Claim/result SQL uses PostgreSQL locking and is covered by focused mocked tests;
this SQLite test does not pretend to verify PostgreSQL concurrency.
"""

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database import get_db
from main import app
from auth import hash_password


class LocalApiFlowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT)
            """))
            connection.execute(text("""
                CREATE TABLE batches (
                    id INTEGER PRIMARY KEY, user_id INTEGER, batch_id TEXT UNIQUE,
                    location TEXT, captured_at TIMESTAMP,
                    total_onions INTEGER DEFAULT 0, grade_a_count INTEGER DEFAULT 0,
                    urs_count INTEGER DEFAULT 0, reject_count INTEGER DEFAULT 0,
                    image_path TEXT, ml_result TEXT
                )
            """))
            connection.execute(text("""
                CREATE TABLE ml_jobs (job_id TEXT, batch_id TEXT, status TEXT)
            """))
            connection.execute(text("""
                CREATE TABLE batch_images (
                    batch_id TEXT PRIMARY KEY, image_path TEXT, content_type TEXT, image_bytes BLOB
                )
            """))
            connection.execute(
                text("INSERT INTO users (id, username, password_hash) VALUES (7, 'farmer', :hash)"),
                {"hash": hash_password("correct-password")},
            )

        def override_db():
            with Session(self.engine) as session:
                yield session

        app.dependency_overrides[get_db] = override_db
        self.addCleanup(app.dependency_overrides.clear)
        self.addCleanup(self.engine.dispose)
        self.storage = patch.dict(os.environ, {
            "CEPA_IMAGE_STORAGE": "database", "ONIONAI_WORKER_TOKEN": "test-worker-token"
        })
        self.storage.start()
        self.addCleanup(self.storage.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_health_checks_database_image_storage(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    def test_authenticated_upload_survives_http_requests_and_worker_downloads_exact_bytes(self):
        unauthorized = self.client.get("/api/batches")
        self.assertIn(unauthorized.status_code, {401, 403})

        wrong = self.client.post("/api/auth/login", json={
            "username": "farmer", "password": "wrong"
        })
        self.assertNotIn("access_token", wrong.json())

        login = self.client.post("/api/auth/login", json={
            "username": "farmer", "password": "correct-password"
        })
        self.assertEqual(login.status_code, 200)
        user_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        created = self.client.post("/api/batches", headers=user_headers, json={
            "batch_id": "local-1", "location": "local-test"
        })
        self.assertEqual(created.status_code, 200)
        original = b"\xff\xd8exact-uploaded-image\xff\xd9"
        uploaded = self.client.post(
            "/api/batches/local-1/image", headers=user_headers,
            files={"file": ("onion.jpg", original, "image/jpeg")},
        )
        self.assertEqual(uploaded.status_code, 200)
        self.assertEqual(uploaded.json()["batch_id"], "local-1")

        with Session(self.engine) as session:
            session.execute(text("""
                INSERT INTO ml_jobs (job_id, batch_id, status)
                VALUES ('job-1', 'local-1', 'processing')
            """))
            session.commit()
        worker_headers = {"Authorization": "Bearer test-worker-token"}
        image = self.client.get("/api/ml/jobs/job-1/image", headers=worker_headers)
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.content, original)
        self.assertEqual(image.headers["content-type"], "image/jpeg")
        self.assertEqual(
            self.client.get("/api/ml/jobs/job-1/image").status_code, 401
        )

        history = self.client.get("/api/batches", headers=user_headers)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()), 1)
        self.assertEqual(history.json()[0]["batch_id"], "local-1")


if __name__ == "__main__":
    unittest.main()
