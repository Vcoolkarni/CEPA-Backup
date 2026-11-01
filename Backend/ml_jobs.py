import hmac
import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import FileResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from ml_results import persist_ml_result
from image_store import IMAGE_STORAGE_DIR as DEFAULT_IMAGE_STORAGE_DIR, load_image


router = APIRouter(prefix="/api/ml/jobs", tags=["ML Jobs"])

MAX_ML_JOB_ATTEMPTS = 3
STALE_JOB_MINUTES = 30
IMAGE_STORAGE_DIR = DEFAULT_IMAGE_STORAGE_DIR

worker_security = HTTPBearer(auto_error=False)


def _non_empty(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    return value


class CreateMLJobRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    batch_id: str

    _validate_batch_id = field_validator("batch_id")(_non_empty)


class WorkerRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    worker_id: str

    _validate_worker_id = field_validator("worker_id")(_non_empty)


class WorkerFailureRequest(WorkerRequest):
    error: str

    _validate_error = field_validator("error")(_non_empty)

class WorkerMLResultRequest(BaseModel):
    batch_id: str
    result: dict


def require_worker_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(worker_security),
) -> None:
    """Authenticate workers independently from normal CEPA user JWTs."""
    expected_token = os.getenv("ONIONAI_WORKER_TOKEN")
    supplied_token = credentials.credentials if credentials else ""

    if (
        not expected_token
        or not supplied_token
        or not hmac.compare_digest(supplied_token, expected_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid worker token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def _isoformat(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


@router.post("")
def create_ml_job(
    payload: CreateMLJobRequest,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    # Lock the batch row so concurrent requests cannot create duplicate active jobs.
    batch = db.execute(
        text("""
            SELECT batch_id, image_path
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
            FOR UPDATE
        """),
        {"batch_id": payload.batch_id, "user_id": current_user},
    ).fetchone()

    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if not batch.image_path:
        raise HTTPException(status_code=400, detail="Batch image is not available")

    active_job = db.execute(
        text("""
            SELECT job_id, batch_id, status
            FROM ml_jobs
            WHERE batch_id = :batch_id
              AND status IN ('pending', 'processing')
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """),
        {"batch_id": payload.batch_id},
    ).fetchone()

    if active_job:
        return dict(active_job._mapping)

    job_id = str(uuid4())
    job = db.execute(
        text("""
            INSERT INTO ml_jobs (job_id, batch_id, status)
            VALUES (:job_id, :batch_id, 'pending')
            RETURNING job_id, batch_id, status
        """),
        {"job_id": job_id, "batch_id": payload.batch_id},
    ).fetchone()
    db.commit()
    return dict(job._mapping)


@router.get("/next", dependencies=[Depends(require_worker_token)])
def claim_next_ml_job(
    x_worker_id: str = Header(..., alias="X-Worker-ID", min_length=1),
    db: Session = Depends(get_db),
):
    worker_id = x_worker_id.strip()
    if not worker_id:
        raise HTTPException(status_code=422, detail="X-Worker-ID must not be empty")

    # Recover stale claims in the same transaction immediately before claiming.
    db.execute(
        text("""
            UPDATE ml_jobs
            SET status = 'failed',
                completed_at = CURRENT_TIMESTAMP,
                error = COALESCE(error, 'Job claim expired')
            WHERE status = 'processing'
              AND claimed_at < CURRENT_TIMESTAMP - (:minutes * INTERVAL '1 minute')
              AND attempts >= :max_attempts
        """),
        {"minutes": STALE_JOB_MINUTES, "max_attempts": MAX_ML_JOB_ATTEMPTS},
    )
    db.execute(
        text("""
            UPDATE ml_jobs
            SET status = 'pending',
                worker_id = NULL,
                claimed_at = NULL,
                error = COALESCE(error, 'Job claim expired')
            WHERE status = 'processing'
              AND claimed_at < CURRENT_TIMESTAMP - (:minutes * INTERVAL '1 minute')
              AND attempts < :max_attempts
        """),
        {"minutes": STALE_JOB_MINUTES, "max_attempts": MAX_ML_JOB_ATTEMPTS},
    )

    # SKIP LOCKED makes concurrent workers claim distinct pending rows atomically.
    job = db.execute(
        text("""
            WITH next_job AS (
                SELECT j.id
                FROM ml_jobs AS j
                JOIN batches AS b ON b.batch_id = j.batch_id
                WHERE j.status = 'pending'
                  AND b.image_path IS NOT NULL
                  AND b.image_path <> ''
                ORDER BY j.created_at, j.id
                FOR UPDATE OF j SKIP LOCKED
                LIMIT 1
            )
            UPDATE ml_jobs AS jobs
            SET status = 'processing',
                attempts = jobs.attempts + 1,
                worker_id = :worker_id,
                claimed_at = CURRENT_TIMESTAMP,
                completed_at = NULL
            FROM next_job
            WHERE jobs.id = next_job.id
            RETURNING jobs.job_id, jobs.batch_id, jobs.attempts
        """),
        {"worker_id": worker_id},
    ).fetchone()

    if not job:
        db.commit()
        return {"job": None}

    batch = db.execute(
        text("SELECT image_path FROM batches WHERE batch_id = :batch_id"),
        {"batch_id": job.batch_id},
    ).fetchone()
    db.commit()

    return {
        "job_id": job.job_id,
        "batch_id": job.batch_id,
        "image_path": batch.image_path if batch else None,
        "attempts": job.attempts,
    }


@router.get("/{job_id}")
def get_ml_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    job = db.execute(
        text("""
            SELECT j.job_id, j.batch_id, j.status, j.attempts,
                   j.created_at, j.claimed_at, j.completed_at, j.error
            FROM ml_jobs AS j
            JOIN batches AS b ON b.batch_id = j.batch_id
            WHERE j.job_id = :job_id
              AND b.user_id = :user_id
        """),
        {"job_id": job_id, "user_id": current_user},
    ).fetchone()

    if not job:
        raise HTTPException(status_code=404, detail="ML job not found")

    return {
        "job_id": job.job_id,
        "batch_id": job.batch_id,
        "status": job.status,
        "attempts": job.attempts,
        "created_at": _isoformat(job.created_at),
        "claimed_at": _isoformat(job.claimed_at),
        "completed_at": _isoformat(job.completed_at),
        "error": job.error,
    }


@router.get("/{job_id}/image", dependencies=[Depends(require_worker_token)])
def get_ml_job_image(job_id: str, db: Session = Depends(get_db)):
    job = db.execute(
        text("""
            SELECT b.batch_id, b.image_path
            FROM ml_jobs AS j
            JOIN batches AS b ON b.batch_id = j.batch_id
            WHERE j.job_id = :job_id
              AND j.status = 'processing'
        """),
        {"job_id": job_id},
    ).fetchone()

    if not job:
        raise HTTPException(status_code=404, detail="Processing ML job not found")

    stored = load_image(db, job.batch_id, job.image_path or "", IMAGE_STORAGE_DIR)
    if isinstance(stored, Path):
        return FileResponse(stored)
    image_bytes, content_type = stored
    return Response(content=image_bytes, media_type=content_type)


@router.post("/{job_id}/complete", dependencies=[Depends(require_worker_token)])
def complete_ml_job(
    job_id: str,
    payload: WorkerRequest,
    db: Session = Depends(get_db),
):
    job = db.execute(
        text("""
            UPDATE ml_jobs
            SET status = 'completed',
                completed_at = CURRENT_TIMESTAMP,
                error = NULL
            WHERE job_id = :job_id
              AND status = 'processing'
              AND worker_id = :worker_id
            RETURNING job_id, batch_id, status
        """),
        {"job_id": job_id, "worker_id": payload.worker_id},
    ).fetchone()

    if not job:
        db.rollback()
        raise HTTPException(status_code=409, detail="Job is not claimed by this worker")

    db.commit()
    return dict(job._mapping)



@router.post("/{job_id}/result", dependencies=[Depends(require_worker_token)])
def submit_ml_job_result(
    job_id: str,
    payload: WorkerMLResultRequest,
    x_worker_id: str = Header(..., alias="X-Worker-ID", min_length=1),
    db: Session = Depends(get_db),
):
    worker_id = x_worker_id.strip()
    if not worker_id:
        raise HTTPException(status_code=422, detail="X-Worker-ID must not be empty")

    job = db.execute(
        text("""
            SELECT j.job_id, j.batch_id, j.status, j.worker_id,
                   b.id AS batch_db_id
            FROM ml_jobs AS j
            JOIN batches AS b ON b.batch_id = j.batch_id
            WHERE j.job_id = :job_id
            FOR UPDATE OF j
        """),
        {"job_id": job_id},
    ).fetchone()

    if not job:
        db.rollback()
        raise HTTPException(status_code=404, detail="ML job not found")
    if job.status != "processing":
        db.rollback()
        raise HTTPException(status_code=409, detail="ML job is not processing")
    if job.worker_id != worker_id:
        db.rollback()
        raise HTTPException(status_code=409, detail="Job is not claimed by this worker")
    if payload.batch_id != job.batch_id:
        db.rollback()
        raise HTTPException(status_code=400, detail="Result batch_id does not match job")

    try:
        persist_ml_result(db, job.batch_db_id, payload.result)
        completed = db.execute(
            text("""
                UPDATE ml_jobs
                SET status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error = NULL
                WHERE job_id = :job_id
                  AND status = 'processing'
                  AND worker_id = :worker_id
                RETURNING job_id, batch_id, status
            """),
            {"job_id": job_id, "worker_id": worker_id},
        ).fetchone()

        if not completed:
            raise RuntimeError("ML job state changed during result submission")

        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="ML result persistence failed")

    return dict(completed._mapping)

@router.post("/{job_id}/fail", dependencies=[Depends(require_worker_token)])
def fail_ml_job(
    job_id: str,
    payload: WorkerFailureRequest,
    db: Session = Depends(get_db),
):
    job = db.execute(
        text("""
            UPDATE ml_jobs
            SET status = CASE
                    WHEN attempts < :max_attempts THEN 'pending'
                    ELSE 'failed'
                END,
                worker_id = CASE
                    WHEN attempts < :max_attempts THEN NULL
                    ELSE worker_id
                END,
                claimed_at = CASE
                    WHEN attempts < :max_attempts THEN NULL
                    ELSE claimed_at
                END,
                completed_at = CASE
                    WHEN attempts < :max_attempts THEN NULL
                    ELSE CURRENT_TIMESTAMP
                END,
                error = :error
            WHERE job_id = :job_id
              AND status = 'processing'
              AND worker_id = :worker_id
            RETURNING job_id, batch_id, status, attempts
        """),
        {
            "job_id": job_id,
            "worker_id": payload.worker_id,
            "error": payload.error,
            "max_attempts": MAX_ML_JOB_ATTEMPTS,
        },
    ).fetchone()

    if not job:
        db.rollback()
        raise HTTPException(status_code=409, detail="Job is not claimed by this worker")

    db.commit()
    return dict(job._mapping)
