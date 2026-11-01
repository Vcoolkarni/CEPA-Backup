"""Select a deterministic, non-destructive 20-group CEPA pilot review sample."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUTOMATED = HERE.parent
REVIEW = AUTOMATED.parent / "review"
PRIORITY = ["Botrytis Leaf Blight", "Downy Mildew", "Purple Blotch", "Stemphylium Leaf Blight"]
GEOMETRY_FLAGS = {"same_class_overlap", "very_high_same_class_overlap", "near_duplicate_same_class_boxes",
                  "large_box", "small_box", "minor_coordinate_overflow", "conflicting_class_assignments",
                  "dense_annotation_pattern", "background_like_box_proxy", "polygon_annotation_rows",
                  "mixed_detection_polygon_format", "empty_label"}
ISSUE_FLAGS = {
    "overlapping boxes": {"same_class_overlap", "very_high_same_class_overlap", "near_duplicate_same_class_boxes"},
    "oversized boxes": {"large_box"},
    "tiny boxes": {"small_box"},
    "conflicting annotations": {"conflicting_class_assignments"},
    "poor image quality": {"blur_proxy", "low_resolution", "poor_illumination_proxy",
                           "severe_image_quality_proxy", "low_contrast_proxy"},
}
PLAN = {
    "Botrytis Leaf Blight": ["conflicting annotations", "overlapping boxes", "oversized boxes", "tiny boxes", "poor image quality"],
    "Downy Mildew": ["conflicting annotations", "overlapping boxes", "oversized boxes", "tiny boxes", "poor image quality"],
    "Purple Blotch": ["conflicting annotations", "overlapping boxes", "oversized boxes", "tiny boxes", "apparently clean box geometry"],
    "Stemphylium Leaf Blight": ["conflicting annotations", "poor image quality", "oversized boxes", "tiny boxes", "apparently clean box geometry"],
}
DECISION_FIELDS = ("review_status", "reviewer_decision", "reviewer", "reviewer_notes",
                   "correction_requirements", "reviewed_at")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def choose(groups):
    selected, used = [], set()
    for disease in PRIORITY:
        for category in PLAN[disease]:
            candidates = []
            for group in groups:
                if group["image_id"] in used or disease not in {r["disease_class"] for r in group["rows"]}:
                    continue
                flags = group["findings"].get("issue_counts", {})
                if category == "apparently clean box geometry":
                    if GEOMETRY_FLAGS.intersection(flags):
                        continue
                elif not ISSUE_FLAGS[category].intersection(flags):
                    continue
                classes = {r["disease_class"] for r in group["rows"]}
                off_target = len(set(flags) - ISSUE_FLAGS.get(category, set()))
                # Single-class images are simpler controls; lower incidental-warning count
                # makes the targeted issue easier for a reviewer to isolate.
                score = (len(classes) != 1, off_target, len(flags), group["image_id"])
                candidates.append((score, group))
            if not candidates:
                raise ValueError(f"No unused focused group for {disease}: {category}")
            group = min(candidates, key=lambda item: item[0])[1]
            used.add(group["image_id"])
            selected.append({"image_id": group["image_id"], "primary_class": disease,
                             "pilot_category": category, "severity": group["severity"],
                             "queue": group["queue"], "issue_counts": group["findings"]["issue_counts"],
                             "source_ids": group["findings"]["source_ids"],
                             "original": group["original"], "annotated": group["annotated"],
                             "class_rows": [{"class_id": r["class_id"], "disease_class": r["disease_class"]}
                                            for r in group["rows"]]})
    if len(selected) != 20 or len(used) != 20:
        raise ValueError("Pilot must contain exactly 20 unique groups")
    return selected


def prepare():
    import sys
    sys.path.insert(0, str(REVIEW))
    import review_dashboard as dashboard
    selected = choose(dashboard.joined_focused())
    manifest_path = HERE / "pilot_queue.json"
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if [x["image_id"] for x in previous] != [x["image_id"] for x in selected]:
            raise ValueError("Existing pilot differs; preserve reviewer decisions and inspect before replacing")
    else:
        manifest_path.write_text(json.dumps(selected, indent=2) + "\n", encoding="utf-8")
    pilot_csv = HERE / "pilot_reviews.csv"
    old = {(r["queue"], r["image_id"], r["class_id"]): r for r in read_csv(pilot_csv)} if pilot_csv.exists() else {}
    chosen = {x["image_id"] for x in selected}
    original = [r for r in read_csv(REVIEW / "queue_reviews.csv") if r["image_id"] in chosen]
    rows = []
    for row in original:
        key = (row["queue"], row["image_id"], row["class_id"])
        copy = {field: row[field] for field in dashboard.FIELDS}
        for field in DECISION_FIELDS:
            copy[field] = old.get(key, {}).get(field, "")
        rows.append(copy)
    if len({(r["queue"], r["image_id"], r["class_id"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate image/class pilot review row")
    if old and set(old) != {(r["queue"], r["image_id"], r["class_id"]) for r in rows}:
        raise ValueError("Existing pilot decisions have mismatched keys; preserve and inspect")
    if not pilot_csv.exists():
        with pilot_csv.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, dashboard.FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    print(f"Pilot: {len(selected)} unique image groups, {len(rows)} image/class rows")
    print("Primary-class groups:", dict(Counter(x["primary_class"] for x in selected)))
    print("Issue categories:", dict(Counter(x["pilot_category"] for x in selected)))


if __name__ == "__main__":
    prepare()
