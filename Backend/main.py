from fastapi import FastAPI, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from auth import hash_password, verify_password, create_access_token, get_current_user
from image_store import image_storage_mode, save_image

app = FastAPI(title="Cepa API", version="1.0.0")
from ml_results import router as ml_results_router
from ml_jobs import router as ml_jobs_router
from batch_history import router as batch_history_router
from suggestions import router as suggestions_router
app.include_router(ml_results_router)
app.include_router(ml_jobs_router)
app.include_router(batch_history_router)
app.include_router(suggestions_router)


class UserCreate(BaseModel):
    username: str
    password: str



class DefectCreate(BaseModel):
    defect_type: str
    confidence: float | None = None
    severity: str | None = None


class OnionCreate(BaseModel):
    diameter_mm: float | None = None
    undersized: bool = False
    grade: str | None = None
    confidence: float | None = None


class BatchCreate(BaseModel):
    batch_id: str
    location: str | None = None
    total_onions: int = 0
    grade_a_count: int = 0
    urs_count: int = 0
    reject_count: int = 0


@app.get("/")
def root():
    return {"message": "Cepa API is running"}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    storage_mode = image_storage_mode()
    db.execute(text("SELECT 1"))
    if storage_mode == "database":
        db.execute(text("SELECT 1 FROM batch_images LIMIT 0"))
    return {"status": "healthy", "database": "connected"}

    
@app.get("/api/batches")
def get_batches(db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            SELECT id, batch_id, location, captured_at,
                   total_onions, grade_a_count, urs_count, reject_count, image_path
            FROM batches
            WHERE user_id = :user_id
            ORDER BY captured_at DESC
        """),
        {"user_id": current_user}
    )

    return [
        {
            "id": row.id,
            "batch_id": row.batch_id,
            "location": row.location,
            "captured_at": row.captured_at.isoformat() if row.captured_at else None,
            "total_onions": row.total_onions,
            "grade_a_count": row.grade_a_count,
            "urs_count": row.urs_count,
            "reject_count": row.reject_count,
        "image_path": row.image_path,
        }
        for row in result
    ]


@app.post("/api/batches")
def create_batch(batch: BatchCreate, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            INSERT INTO batches
            (user_id, batch_id, location, total_onions, grade_a_count, urs_count, reject_count)
            VALUES
            (:user_id, :batch_id, :location, :total_onions, :grade_a_count, :urs_count, :reject_count)
            RETURNING id, batch_id
        """),
        {**batch.model_dump(), "user_id": current_user}
    )
    row = result.fetchone()
    db.commit()

    return {
        "id": row.id,
        "batch_id": row.batch_id,
        "message": "Batch created successfully"
    }


@app.get("/api/batches/{batch_id}")
def get_batch(batch_id: str, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            SELECT id, batch_id, location, captured_at,
                   total_onions, grade_a_count, urs_count, reject_count, image_path
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
        """),
        {"batch_id": batch_id, "user_id": current_user}
    )

    row = result.fetchone()

    if not row:
        return {"error": "Batch not found"}

    return {
        "id": row.id,
        "batch_id": row.batch_id,
        "location": row.location,
        "captured_at": row.captured_at.isoformat() if row.captured_at else None,
        "total_onions": row.total_onions,
        "grade_a_count": row.grade_a_count,
        "urs_count": row.urs_count,
        "reject_count": row.reject_count,
        "image_path": row.image_path,
    }


@app.post("/api/batches/{batch_id}/onions")
def add_onion(batch_id: str, onion: OnionCreate, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            INSERT INTO onions
            (batch_id, diameter_mm, undersized, grade, confidence)
            SELECT id, :diameter_mm, :undersized, :grade, :confidence
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
            RETURNING id
        """),
        {
            "batch_id": batch_id,
            "user_id": current_user,
            "diameter_mm": onion.diameter_mm,
            "undersized": onion.undersized,
            "grade": onion.grade,
            "confidence": onion.confidence,
        }
    )

    row = result.fetchone()

    if not row:
        return {"error": "Batch not found"}

    db.commit()

    return {
        "id": row.id,
        "batch_id": batch_id,
        "message": "Onion result added successfully"
    }


@app.get("/api/batches/{batch_id}/onions")
def get_onions(batch_id: str, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            SELECT o.id, o.diameter_mm, o.undersized, o.grade, o.confidence
            FROM onions o
            JOIN batches b ON o.batch_id = b.id
            WHERE b.batch_id = :batch_id
              AND b.user_id = :user_id
            ORDER BY o.id
        """),
        {"batch_id": batch_id, "user_id": current_user}
    )

    return [dict(row._mapping) for row in result.fetchall()]


@app.post("/api/onions/{onion_id}/defects")
def add_defect(onion_id: int, defect: DefectCreate, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            INSERT INTO defects
            (onion_id, defect_type, confidence, severity)
            SELECT :onion_id, :defect_type, :confidence, :severity
            FROM onions o
            JOIN batches b ON o.batch_id = b.id
            WHERE o.id = :onion_id
              AND b.user_id = :user_id
            RETURNING id
        """),
        {
            "onion_id": onion_id,
            "user_id": current_user,
            "defect_type": defect.defect_type,
            "confidence": defect.confidence,
            "severity": defect.severity,
        }
    )
    row = result.fetchone()
    db.commit()

    return {
        "id": row.id,
        "onion_id": onion_id,
        "message": "Defect added successfully"
    }


@app.get("/api/onions/{onion_id}/defects")
def get_defects(onion_id: int, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            SELECT d.id, d.defect_type, d.confidence, d.severity
            FROM defects d
            JOIN onions o ON d.onion_id = o.id
            JOIN batches b ON o.batch_id = b.id
            WHERE d.onion_id = :onion_id
              AND b.user_id = :user_id
            ORDER BY d.id
        """),
        {"onion_id": onion_id, "user_id": current_user}
    )

    return [dict(row._mapping) for row in result.fetchall()]


@app.get("/api/batches/{batch_id}/summary")
def get_batch_summary(batch_id: str, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    result = db.execute(
        text("""
            SELECT
                b.batch_id,
                b.location,
                b.captured_at,
                COUNT(DISTINCT o.id) AS onion_count,
                COUNT(DISTINCT CASE WHEN o.grade = 'A' THEN o.id END) AS grade_a_count,
                COUNT(DISTINCT CASE WHEN o.undersized = true THEN o.id END) AS undersized_count,
                COUNT(DISTINCT d.id) AS defect_count
            FROM batches b
            LEFT JOIN onions o ON o.batch_id = b.id
            LEFT JOIN defects d ON d.onion_id = o.id
            WHERE b.batch_id = :batch_id
              AND b.user_id = :user_id
            GROUP BY b.id
        """),
        {"batch_id": batch_id, "user_id": current_user}
    )

    row = result.fetchone()

    if not row:
        return {"error": "Batch not found"}

    return dict(row._mapping)


@app.post("/api/auth/register")
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.execute(
        text("SELECT id FROM users WHERE username = :username"),
        {"username": user.username}
    ).fetchone()

    if existing:
        return {"error": "Username already exists"}

    result = db.execute(
        text("""
            INSERT INTO users (username, password_hash)
            VALUES (:username, :password_hash)
            RETURNING id, username
        """),
        {
            "username": user.username,
            "password_hash": hash_password(user.password),
        }
    )

    row = result.fetchone()
    db.commit()

    return {
        "id": row.id,
        "username": row.username,
        "message": "User registered successfully"
    }


class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/api/auth/login")
def login(user: LoginRequest, db: Session = Depends(get_db)):
    result = db.execute(
        text("SELECT id, username, password_hash FROM users WHERE username = :username"),
        {"username": user.username}
    )
    row = result.fetchone()

    if not row or not verify_password(user.password, row.password_hash):
        return {"error": "Invalid username or password"}

    token = create_access_token(row.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": row.id,
        "username": row.username
    }

from fastapi import UploadFile, File, HTTPException
from uuid import uuid4

@app.post("/api/batches/{batch_id}/image")
async def upload_batch_image(
    batch_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    allowed_types = {"image/jpeg", "image/png", "image/webp"}

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and WebP images are allowed"
        )

    batch = db.execute(
        text("""
            SELECT id
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
        """),
        {
            "batch_id": batch_id,
            "user_id": current_user,
        },
    ).fetchone()

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Batch not found"
        )

    extension = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }[file.content_type]

    filename = f"{uuid4().hex}{extension}"

    contents = await file.read(10 * 1024 * 1024 + 1)

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image must be 10 MB or smaller"
        )

    relative_path = f"/storage/images/{filename}"
    save_image(db, batch_id, relative_path, file.content_type, contents)

    db.execute(
        text("""
            UPDATE batches
            SET image_path = :image_path
            WHERE id = :batch_id
        """),
        {
            "image_path": relative_path,
            "batch_id": batch.id,
        },
    )

    db.commit()

    return {
        "message": "Image uploaded successfully",
        "batch_id": batch_id,
        "image_path": relative_path,
        "filename": filename,
    }

@app.get("/api/batches/{batch_id}/ml-result")
def get_ml_result(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    result = db.execute(
        text("""
            SELECT ml_result
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
        """),
        {
            "batch_id": batch_id,
            "user_id": current_user,
        },
    ).fetchone()

    if not result:
        raise HTTPException(status_code=404, detail="Batch not found")

    if result.ml_result is None:
        raise HTTPException(status_code=404, detail="ML result not available")

    return {
        "batch_id": batch_id,
        "result": result.ml_result,
    }
