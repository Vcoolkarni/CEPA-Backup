"""Prototype grading; no claim of an official agricultural standard."""
from dataclasses import dataclass
import math
from config import MIN_DIAMETER_MM, MAX_DIAMETER_MM


@dataclass
class GradeResult:
    grade: str
    reason: str


def size_flags(diameter_mm):
    if not isinstance(diameter_mm, (int, float)) or not math.isfinite(diameter_mm) or diameter_mm <= 0:
        raise ValueError("Diameter must be a finite positive number.")
    undersized = diameter_mm < MIN_DIAMETER_MM
    oversized = diameter_mm > MAX_DIAMETER_MM
    return {"undersized": undersized, "oversized": oversized,
            "size_status": "undersized" if undersized else "oversized" if oversized else "within_range"}


def classify_onion(diameter_mm, rotten, sprout, double_split):
    flags = size_flags(diameter_mm)
    reasons = []
    if flags["undersized"]:
        reasons.append("Undersized onion")
    if flags["oversized"]:
        reasons.append("Oversized onion")
    if rotten:
        reasons.append("Rot detected")
    if sprout:
        reasons.append("Sprouting detected")
    if double_split:
        reasons.append("Double-split / misshaped onion")
    return GradeResult("URS", "; ".join(reasons)) if reasons else GradeResult(
        "Grade A", "Size and assessed visual criteria acceptable")
  