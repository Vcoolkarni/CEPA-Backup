"""Run the CEPA bulb API smoke test against an explicitly supplied EMPTY PostgreSQL DB.

Set CEPA_TEST_DATABASE_URL to a direct connection. Optionally set
CEPA_TEST_POOLED_DATABASE_URL to the matching pooled connection for API checks.
The script refuses existing public objects, never drops the database, and
never prints secrets.
"""

import os
import secrets
import sys
from getpass import getpass
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import psycopg


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = (
    ROOT / "migrations" / "000_initial_schema.sql",
    ROOT / "migrations" / "001_batch_images.sql",
)


class NonEmptyDatabaseError(RuntimeError):
    """The supplied database already has objects in its public schema."""


def validate_test_database_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"postgresql", "postgres"} or not parsed.hostname:
        raise ValueError("A PostgreSQL connection URL is required")
    if parsed.hostname.endswith(".neon.tech"):
        if "-pooler" in parsed.hostname:
            raise ValueError("Use a direct Neon URL for schema validation")
        sslmode = parse_qs(parsed.query).get("sslmode", [""])[0]
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise ValueError("Neon URL must require TLS")


def validate_pooled_database_url(direct_url: str, pooled_url: str) -> None:
    direct = urlparse(direct_url)
    pooled = urlparse(pooled_url)
    if not (direct.hostname or "").endswith(".neon.tech"):
        raise ValueError("Pooled verification requires a direct Neon URL")
    if not (pooled.hostname or "").endswith(".neon.tech") or "-pooler" not in (pooled.hostname or ""):
        raise ValueError("Provide the matching pooled Neon URL")
    if pooled.hostname.replace("-pooler", "", 1) != direct.hostname or pooled.path != direct.path:
        raise ValueError("Direct and pooled URLs must target the same Neon endpoint and database")
    if pooled.username != direct.username:
        raise ValueError("Direct and pooled URLs must use the same Neon role")
    sslmode = parse_qs(pooled.query).get("sslmode", [""])[0]
    if sslmode not in {"require", "verify-ca", "verify-full"}:
        raise ValueError("Pooled Neon URL must require TLS")


def require_empty_database(url: str) -> None:
    with psycopg.connect(url) as connection:
        database_name = connection.execute("SELECT current_database()").fetchone()[0]
        existing = connection.execute(
            """SELECT c.relname FROM pg_class AS c
               JOIN pg_namespace AS n ON n.oid = c.relnamespace
               WHERE n.nspname = 'public' LIMIT 1"""
        ).fetchone()
        if existing:
            raise NonEmptyDatabaseError("The public schema is not empty")
        print(f"Fresh database verified: {database_name}")


def apply_migrations_twice(url: str) -> None:
    with psycopg.connect(url) as connection:
        with connection.transaction():
            for _ in range(2):
                for path in MIGRATIONS:
                    # These migrations use one simple SQL statement per terminator
                    # line; semicolons in explanatory comments are not delimiters.
                    statement_lines = []
                    for line in path.read_text(encoding="utf-8").splitlines():
                        statement_lines.append(line)
                        if line.rstrip().endswith(";") and not line.lstrip().startswith("--"):
                            connection.execute("\n".join(statement_lines))
                            statement_lines = []
                    if any(line.strip() and not line.lstrip().startswith("--") for line in statement_lines):
                        raise AssertionError(f"Unterminated SQL in {path.name}")
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
        }
        required = {"users", "batches", "onions", "defects", "ml_jobs", "batch_images"}
        if not required.issubset(tables):
            raise AssertionError(f"Migration tables missing: {sorted(required - tables)}")
        print("Migrations applied twice; all six expected tables exist")


def smoke_api(url: str) -> None:
    os.environ["DATABASE_URL"] = url
    os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(32)
    os.environ["ONIONAI_WORKER_TOKEN"] = secrets.token_urlsafe(32)
    os.environ["CEPA_IMAGE_STORAGE"] = "database"
    sys.path.insert(0, str(ROOT))

    from fastapi.testclient import TestClient
    from main import app

    worker_token = os.environ["ONIONAI_WORKER_TOKEN"]
    username = "smoke_" + secrets.token_hex(5)
    password = secrets.token_urlsafe(20)
    batch_id = "smoke-" + secrets.token_hex(8)
    image_bytes = b"\xff\xd8cepa-fresh-postgres-smoke\xff\xd9"

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.post("/api/auth/register", json={
            "username": username, "password": password
        }).status_code == 200
        login = client.post("/api/auth/login", json={
            "username": username, "password": password
        })
        assert login.status_code == 200
        user_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        assert client.post("/api/batches", headers=user_headers, json={
            "batch_id": batch_id
        }).status_code == 200
        upload = client.post(
            f"/api/batches/{batch_id}/image", headers=user_headers,
            files={"file": ("smoke.jpg", image_bytes, "image/jpeg")},
        )
        assert upload.status_code == 200, upload.status_code
        created = client.post("/api/ml/jobs", headers=user_headers, json={
            "batch_id": batch_id
        })
        assert created.status_code == 200, created.status_code
        job_id = created.json()["job_id"]
        worker_headers = {
            "Authorization": "Bearer " + worker_token,
            "X-Worker-ID": "fresh-postgres-smoke",
        }
        claimed = client.get("/api/ml/jobs/next", headers=worker_headers)
        assert claimed.status_code == 200, claimed.status_code
        assert claimed.json()["job_id"] == job_id
        image = client.get(f"/api/ml/jobs/{job_id}/image", headers=worker_headers)
        assert image.status_code == 200 and image.content == image_bytes
        raw_result = {
            "success": True, "status": "completed_without_size",
            "onion_count": 1, "onions": [{"defects": []}],
        }
        submitted = client.post(
            f"/api/ml/jobs/{job_id}/result", headers=worker_headers,
            json={"batch_id": batch_id, "result": raw_result},
        )
        assert submitted.status_code == 200, submitted.status_code
        assert submitted.json()["status"] == "completed"
        status = client.get(f"/api/ml/jobs/{job_id}", headers=user_headers)
        assert status.status_code == 200 and status.json()["status"] == "completed"
        result = client.get(f"/api/batches/{batch_id}/ml-result", headers=user_headers)
        assert result.status_code == 200 and result.json()["result"] == raw_result
        history = client.get("/api/batches", headers=user_headers)
        assert history.status_code == 200
        assert any(row["batch_id"] == batch_id for row in history.json())
        print("API smoke passed: auth, batch, image, claim, download, result, history")


def main() -> int:
    url = os.getenv("CEPA_TEST_DATABASE_URL", "")
    if not url and "--prompt" in sys.argv:
        url = getpass("New empty PostgreSQL URL (input hidden): ")
    if not url:
        print("Provide a NEW EMPTY PostgreSQL URL at the hidden prompt or via CEPA_TEST_DATABASE_URL", file=sys.stderr)
        return 2
    try:
        validate_test_database_url(url)
        pooled_url = os.getenv("CEPA_TEST_POOLED_DATABASE_URL", "")
        if not pooled_url and "--prompt" in sys.argv:
            pooled_url = getpass("Matching pooled Neon URL (optional, input hidden): ")
        if pooled_url:
            validate_pooled_database_url(url, pooled_url)
        require_empty_database(url)
        apply_migrations_twice(url)
        smoke_api(pooled_url or url)
    except NonEmptyDatabaseError:
        print("Refusing non-empty database; no changes made", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"PostgreSQL validation failed: {type(exc).__name__}; no connection details printed", file=sys.stderr)
        return 1
    print("PostgreSQL validation complete; test database was left intact")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
