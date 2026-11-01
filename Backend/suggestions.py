import json
import re
from dataclasses import dataclass
from typing import Any, Protocol

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db


router = APIRouter(prefix="/api/batches", tags=["Suggestions"])
SUPPORTED_DEFECTS = ("rotten", "sprout", "double_split")
DISPLAY_NAMES = {
    "rotten": "Rotten",
    "sprout": "Sprouting",
    "double_split": "Damaged/Double Split",
}


@dataclass(frozen=True)
class SuggestionFacts:
    batch_id: str
    onion_count: int
    detected_defects: frozenset[str]
    status: str
    assessable: bool
    physical_dimensions_confirmed: bool


class SuggestionProvider(Protocol):
    def generate(
        self,
        facts: SuggestionFacts,
        deterministic_response: dict[str, Any],
    ) -> dict[str, Any] | None: ...


class DeterministicSuggestionProvider:
    def generate(
        self,
        facts: SuggestionFacts,
        deterministic_response: dict[str, Any],
    ) -> dict[str, Any] | None:
        return None


def get_suggestion_provider() -> SuggestionProvider:
    # No LLM provider is configured in the current backend. This dependency is
    # intentionally swappable when a provider and secret are configured later.
    return DeterministicSuggestionProvider()


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _defect_class(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    defect_class = value.get("class")
    return defect_class if defect_class in SUPPORTED_DEFECTS else None


def extract_suggestion_facts(batch_id: str, ml_result: Any) -> SuggestionFacts:
    if isinstance(ml_result, str):
        try:
            ml_result = json.loads(ml_result)
        except json.JSONDecodeError:
            ml_result = {}
    result = _as_dict(ml_result)
    detected: set[str] = set()

    for field in ("all_defects_detected", "review_defects"):
        values = result.get(field)
        if isinstance(values, list):
            detected.update(
                defect
                for item in values
                if (defect := _defect_class(item)) is not None
            )

    onions = result.get("onions")
    if not isinstance(onions, list):
        onions = []
    for onion_value in onions:
        onion = _as_dict(onion_value)
        for defect in SUPPORTED_DEFECTS:
            if onion.get(defect) is True:
                detected.add(defect)
        onion_defects = onion.get("defects")
        if isinstance(onion_defects, list):
            detected.update(
                defect
                for item in onion_defects
                if (defect := _defect_class(item)) is not None
            )

    defect_counts = _as_dict(_as_dict(result.get("summary")).get("defect_counts"))
    for defect in SUPPORTED_DEFECTS:
        value = defect_counts.get(defect)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
            detected.add(defect)

    status = str(result.get("status") or "unknown").strip().lower()
    calibration = _as_dict(result.get("size_calibration"))
    dimensions_confirmed = bool(
        result.get("reference_confirmed") is True
        and calibration.get("physical_dimensions_confirmed") is True
    )
    assessable = bool(
        result.get("success") is True
        and status in {"success", "assessable"}
        and dimensions_confirmed
    )
    onion_count_value = result.get("onion_count")
    onion_count = (
        int(onion_count_value)
        if isinstance(onion_count_value, (int, float))
        and not isinstance(onion_count_value, bool)
        and onion_count_value >= 0
        else len(onions)
    )
    return SuggestionFacts(
        batch_id=batch_id,
        onion_count=onion_count,
        detected_defects=frozenset(detected),
        status=status,
        assessable=assessable,
        physical_dimensions_confirmed=dimensions_confirmed,
    )


def deterministic_suggestion(facts: SuggestionFacts) -> dict[str, Any]:
    defects = facts.detected_defects
    labels = [DISPLAY_NAMES[name] for name in SUPPORTED_DEFECTS if name in defects]
    limitations: list[str] = []
    if not facts.physical_dimensions_confirmed:
        limitations.append(
            "Physical size grading was not confirmed for this inspection."
        )
    if not facts.assessable and facts.status not in {"completed_without_size"}:
        limitations.append(
            "The inspection was not fully assessable; recommendations use only the available model detections."
        )

    if "rotten" in defects:
        priority = "high"
        summary = "The model detected visible rot in this inspection."
        action = "Separate affected onions from unaffected stock and inspect nearby onions."
        reason = "Rotten was present in the OnionAI detections."
        advice = [
            "Separate onions identified with visible rot before sale or storage.",
            "Inspect nearby onions individually for visible quality issues.",
        ]
        if len(defects) > 1:
            advice.append("Sort the batch into separate quality groups before handling.")
    elif defects.intersection({"sprout", "double_split"}):
        priority = "medium"
        summary = "The model detected " + " and ".join(labels) + "."
        advice = []
        if "sprout" in defects:
            advice.append("Prioritize affected sprouting onions for earlier sale or use.")
        if "double_split" in defects:
            advice.append("Sort and separate double-split onions before sale or storage.")
        if len(defects) > 1:
            advice.append("Sort the batch into separate quality groups before handling.")
        action = "Sort affected onions before sale, use, or storage."
        reason = "Sprouting and/or double-split damage was present in the OnionAI detections."
    else:
        priority = "normal"
        summary = "No supported visual defect was detected by OnionAI in this inspection."
        action = "Continue normal handling and routine visual checks."
        reason = "No rotten, sprout, or double_split detection was present in the stored ML result."
        advice = [
            "Keep the onions dry and handle them carefully during storage and transport.",
            "Continue routine visual inspection before sale or use.",
        ]

    return {
        "batch_id": facts.batch_id,
        "summary": summary,
        "recommended_action": action,
        "priority": priority,
        "reason": reason,
        "handling_advice": advice,
        "limitations": limitations,
    }


def _provider_text_is_safe(text_value: str, facts: SuggestionFacts) -> bool:
    text_lower = text_value.lower()
    patterns = {
        "rotten": r"\b(?:rotten|rotting)\b|\bvisible rot\b|\brot detected\b",
        "sprout": r"\bsprout(?:ing|ed)?\b",
        "double_split": r"\bdouble[_ -]?split\b|\bdamaged onions?\b",
    }
    for defect, pattern in patterns.items():
        if defect not in facts.detected_defects and re.search(pattern, text_lower):
            return False
    if re.search(r"\d", text_lower):
        return False
    if re.search(
        r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b",
        text_lower,
    ):
        return False
    if re.search(r"\b(?:grade\s*a|urs|millimet(?:er|re)s?|centimet(?:er|re)s?|mm|cm)\b", text_lower):
        return False
    return True


def validated_provider_response(
    provider_response: dict[str, Any] | None,
    facts: SuggestionFacts,
    fallback: dict[str, Any],
) -> dict[str, Any]:
    if not isinstance(provider_response, dict):
        return fallback

    action = provider_response.get("recommended_action")
    advice = provider_response.get("handling_advice")
    if not isinstance(action, str) or not action.strip():
        return fallback
    if not isinstance(advice, list) or not advice or not all(
        isinstance(item, str) and item.strip() for item in advice
    ):
        return fallback
    provider_text = " ".join([action, *advice])
    if not _provider_text_is_safe(provider_text, facts):
        return fallback

    # Facts, priority, summary, reason, and limitations always remain
    # deterministic. Only safe recommendation prose may come from the provider.
    return {
        **fallback,
        "recommended_action": action.strip(),
        "handling_advice": [item.strip() for item in advice],
    }


@router.post("/{batch_id}/suggestion")
def create_batch_suggestion(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
    provider: SuggestionProvider = Depends(get_suggestion_provider),
):
    batch = db.execute(
        text("""
            SELECT ml_result
            FROM batches
            WHERE batch_id = :batch_id
              AND user_id = :user_id
        """),
        {"batch_id": batch_id, "user_id": current_user},
    ).fetchone()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if batch.ml_result is None:
        raise HTTPException(status_code=404, detail="ML result not available")

    facts = extract_suggestion_facts(batch_id, batch.ml_result)
    fallback = deterministic_suggestion(facts)
    try:
        generated = provider.generate(facts, fallback)
    except Exception:
        generated = None
    return validated_provider_response(generated, facts, fallback)