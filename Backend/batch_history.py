from pathlib import Path, PurePosixPath

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from image_store import delete_database_image, image_storage_mode


router = APIRouter(prefix="/api/batches", tags=["Batches"])
IMAGE_STORAGE_DIR = Path("/opt/cepa/storage/images")


def _remove_batch_image(image_path: str | None) -> None:
    if not image_path:
        return
    if image_storage_mode() == "database":
        return

    stored_path = PurePosixPath(image_path)
    try:
        relative_path = stored_path.relative_to(PurePosixPath("/storage/images"))
    except ValueError:
        return

    storage_root = IMAGE_STORAGE_DIR.resolve()
    candidate = (storage_root / Path(*relative_path.parts)).resolve()
    try:
        candidate.relative_to(storage_root)
    except ValueError:
        return

    if candidate.is_file():
        try:
            candidate.unlink()
        except OSError:
            # The database deletion remains authoritative; an orphaned file can be
            # cleaned separately without making the client retry a completed delete.
            pass


@router.delete("/{batch_id}")
def delete_batch(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    batch = db.execute(
        text("""
            SELECT id, image_path
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
            FOR UPDATE
        """),
        {"batch_id": batch_id, "user_id": current_user},
    ).fetchone()

    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    try:
        delete_database_image(db, batch_id)
        db.execute(
            text("""
                DELETE FROM defects
                WHERE onion_id IN (
                    SELECT id FROM onions WHERE batch_id = :batch_db_id
                )
            """),
            {"batch_db_id": batch.id},
        )
        db.execute(
            text("DELETE FROM onions WHERE batch_id = :batch_db_id"),
            {"batch_db_id": batch.id},
        )
        db.execute(
            text("DELETE FROM ml_jobs WHERE batch_id = :batch_id"),
            {"batch_id": batch_id},
        )
        deleted = db.execute(
            text("""
                DELETE FROM batches
                WHERE id = :batch_db_id
                  AND user_id = :user_id
                RETURNING batch_id
            """),
            {"batch_db_id": batch.id, "user_id": current_user},
        ).fetchone()
        if not deleted:
            raise RuntimeError("Batch ownership changed during deletion")
        db.commit()
    except Exception:
        db.rollback()
        raise

    _remove_batch_image(batch.image_path)
    return {"batch_id": batch_id, "status": "deleted"}
