"""Image persistence for the existing bulb-inspection job flow.

Database mode is intended for short-lived Render Free demos, whose web-service
filesystem is ephemeral. It requires migrations/001_batch_images.sql.
"""

import os
from pathlib import Path, PurePosixPath

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


IMAGE_STORAGE_DIR = Path(os.getenv("CEPA_IMAGE_STORAGE_DIR", "/opt/cepa/storage/images"))
STORAGE_PREFIX = PurePosixPath("/storage/images")


def image_storage_mode() -> str:
    if os.getenv("RENDER") == "true" and "CEPA_IMAGE_STORAGE" not in os.environ:
        raise RuntimeError("CEPA_IMAGE_STORAGE must be set explicitly on Render")
    mode = os.getenv("CEPA_IMAGE_STORAGE", "filesystem").strip().lower()
    if mode not in {"filesystem", "database"}:
        raise RuntimeError("CEPA_IMAGE_STORAGE must be filesystem or database")
    return mode


def _safe_path(image_path: str, storage_dir: Path = IMAGE_STORAGE_DIR) -> Path:
    try:
        relative = PurePosixPath(image_path).relative_to(STORAGE_PREFIX)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Job image not found") from exc
    root = storage_dir.resolve()
    candidate = (root / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Job image not found") from exc
    return candidate


def save_image(db: Session, batch_id: str, image_path: str, content_type: str, data: bytes) -> None:
    if image_storage_mode() == "database":
        db.execute(
            text("""
                INSERT INTO batch_images (batch_id, image_path, content_type, image_bytes)
                VALUES (:batch_id, :image_path, :content_type, :image_bytes)
                ON CONFLICT (batch_id) DO UPDATE SET
                    image_path = EXCLUDED.image_path,
                    content_type = EXCLUDED.content_type,
                    image_bytes = EXCLUDED.image_bytes
            """),
            {"batch_id": batch_id, "image_path": image_path,
             "content_type": content_type, "image_bytes": data},
        )
        return
    candidate = _safe_path(image_path)
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_bytes(data)


def load_image(
    db: Session, batch_id: str, image_path: str, storage_dir: Path = IMAGE_STORAGE_DIR
) -> tuple[bytes, str] | Path:
    if image_storage_mode() == "database":
        row = db.execute(
            text("""
                SELECT image_bytes, content_type
                FROM batch_images
                WHERE batch_id = :batch_id AND image_path = :image_path
            """),
            {"batch_id": batch_id, "image_path": image_path},
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Job image not found")
        return bytes(row.image_bytes), row.content_type
    candidate = _safe_path(image_path, storage_dir)
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="Job image not found")
    return candidate


def delete_database_image(db: Session, batch_id: str) -> None:
    if image_storage_mode() == "database":
        db.execute(text("DELETE FROM batch_images WHERE batch_id = :batch_id"),
                   {"batch_id": batch_id})
