from fastapi import APIRouter, Depends, HTTPException
import json

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user

router = APIRouter(prefix="/api/ml", tags=["ML Results"])


class MLResultRequest(BaseModel):
    batch_id: str
    result: dict


def persist_ml_result(db: Session, batch_db_id: int, result: dict) -> None:
    """Persist a raw OnionAI response and its normalized assessable data."""
    # Always preserve the complete raw OnionAI response.
    db.execute(
        text("""
            UPDATE batches
            SET ml_result = CAST(:ml_result AS JSONB)
            WHERE id = :batch_id
        """),
        {
            "ml_result": json.dumps(result),
            "batch_id": batch_db_id,
        },
    )

    # Only normalize results that were successfully assessed.
    if result.get("success") is True and result.get("status") == "assessable":
        summary = result.get("summary") or {}
        onions = result.get("onions") or []

        # Remove previous normalized results for this batch.
        db.execute(
            text("""
                DELETE FROM defects
                WHERE onion_id IN (
                    SELECT id FROM onions WHERE batch_id = :batch_id
                )
            """),
            {"batch_id": batch_db_id},
        )

        db.execute(
            text("""
                DELETE FROM onions
                WHERE batch_id = :batch_id
            """),
            {"batch_id": batch_db_id},
        )

        # Update batch-level counts.
        db.execute(
            text("""
                UPDATE batches
                SET total_onions = :total_onions,
                    grade_a_count = :grade_a_count,
                    urs_count = :urs_count
                WHERE id = :batch_id
            """),
            {
                "total_onions": summary.get(
                    "assessed_onion_count",
                    len(onions),
                ),
                "grade_a_count": summary.get("grade_a_count", 0),
                "urs_count": summary.get("urs_count", 0),
                "batch_id": batch_db_id,
            },
        )

        # Store each assessed onion.
        for onion in onions:
            onion_row = db.execute(
                text("""
                    INSERT INTO onions (
                        batch_id,
                        diameter_mm,
                        undersized,
                        grade,
                        confidence
                    )
                    VALUES (
                        :batch_id,
                        :diameter_mm,
                        :undersized,
                        :grade,
                        :confidence
                    )
                    RETURNING id
                """),
                {
                    "batch_id": batch_db_id,
                    "diameter_mm": onion.get("diameter_mm"),
                    "undersized": bool(onion.get("undersized", False)),
                    "grade": onion.get("grade"),
                    "confidence": onion.get("confidence"),
                },
            ).fetchone()

            onion_db_id = onion_row.id

            # Store the defects associated with this onion.
            for defect in onion.get("defects") or []:
                db.execute(
                    text("""
                        INSERT INTO defects (
                            onion_id,
                            defect_type,
                            confidence,
                            severity
                        )
                        VALUES (
                            :onion_id,
                            :defect_type,
                            :confidence,
                            :severity
                        )
                    """),
                    {
                        "onion_id": onion_db_id,
                        "defect_type": defect.get("class"),
                        "confidence": defect.get("confidence"),
                        "severity": None,
                    },
                )


@router.post("/results")
def save_ml_result(
    payload: MLResultRequest,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    result = payload.result

    batch = db.execute(
        text("""
            SELECT id
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
        """),
        {
            "batch_id": payload.batch_id,
            "user_id": current_user,
        },
    ).fetchone()

    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    batch_db_id = batch.id
    persist_ml_result(db, batch_db_id, result)
    db.commit()

    return {
        "message": "ML result saved successfully",
        "batch_id": payload.batch_id,
        "normalized": (
            result.get("success") is True
            and result.get("status") == "assessable"
        ),
    }
