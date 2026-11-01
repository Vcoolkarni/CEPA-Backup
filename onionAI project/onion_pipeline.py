"""Local image assessment with one inference per model and explicit review handling."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import threading
from uuid import uuid4

import config
from size_measurement import measure_image, read_image
from quality_engine import classify_onion, size_flags

DEFECT_MODEL_PATH = config.DEFECT_MODEL_PATH
defect_model = None
_defect_lock = threading.Lock()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def empty_summary():
    return {"grade_a_count": 0, "urs_count": 0, "assessed_onion_count": 0,
            "grade_a_percentage": None, "urs_percentage": None,
            "defect_counts": {name: 0 for name in config.SUPPORTED_DEFECTS},
            "undersized_count": 0, "oversized_count": 0}


def new_result(image_path):
    path = str(image_path).strip().strip('"')
    return {"schema_version": config.SCHEMA_VERSION, "report_id": uuid4().hex,
            "timestamp": timestamp(), "models": config.model_metadata(), "grading_rules": config.grading_rules(),
            "image": path, "image_name": Path(path).name, "success": False, "status": "error",
            "message": "", "failure": None, "onion_count": 0, "detected_onion_count": 0,
            "size_calibration": None, "onions": [], "all_defects_detected": [],
            "defect_detection_count": 0, "review_defects": [], "review_required": False,
            "summary": empty_summary()}


def failed_result(result, status, code, message):
    result.update(success=False, status=status, message=message,
                  failure={"code": code, "message": message})
    return result


def get_defect_model():
    global defect_model
    if defect_model is None:
        if not DEFECT_MODEL_PATH.is_file():
            raise FileNotFoundError(f"Defect checkpoint missing: {DEFECT_MODEL_PATH}")
        from ultralytics import YOLO
        loaded = YOLO(str(DEFECT_MODEL_PATH))
        if loaded.names != config.DEFECT_CLASSES:
            raise ValueError(f"Unexpected defect classes: {loaded.names}")
        defect_model = loaded
    return defect_model


def detect_defects(image):
    with _defect_lock:
        results = get_defect_model().predict(source=image, conf=config.DEFECT_CONFIDENCE,
                                             imgsz=config.IMAGE_SIZE, device=config.DEVICE,
                                             save=False, verbose=False)
    if not results:
        raise RuntimeError("Defect model produced no prediction result.")
    result = results[0]
    if result.boxes is None:
        return []
    boxes = result.boxes.xyxy.cpu().numpy()
    classes = result.boxes.cls.cpu().numpy().astype(int)
    confidences = result.boxes.conf.cpu().numpy()
    detections = []
    for box, cls, confidence in zip(boxes, classes, confidences):
        name = result.names[int(cls)]
        if name not in config.SUPPORTED_DEFECTS:
            continue
        detections.append({"id": len(detections)+1, "class": name,
                           "confidence": round(float(confidence), 4),
                           "box": [float(v) for v in box]})
    return detections


def association_score(defect_box, onion_box):
    """Containment/overlap dominate; nearby disjoint boxes have a weaker score."""
    dx1, dy1, dx2, dy2 = defect_box
    ox1, oy1, ox2, oy2 = onion_box
    dw, dh = max(0, dx2-dx1), max(0, dy2-dy1)
    ow, oh = max(0, ox2-ox1), max(0, oy2-oy1)
    if min(dw, dh, ow, oh) <= 0:
        return None
    intersection = max(0, min(dx2, ox2)-max(dx1, ox1)) * max(0, min(dy2, oy2)-max(dy1, oy1))
    coverage = intersection/(dw*dh)
    iou = intersection/(dw*dh+ow*oh-intersection)
    cx, cy = (dx1+dx2)/2, (dy1+dy2)/2
    contained = ox1 <= cx <= ox2 and oy1 <= cy <= oy2
    distance = math.hypot(cx-(ox1+ox2)/2, cy-(oy1+oy2)/2)/max(ow, oh)
    if coverage >= 0.1 or contained:
        return 2*coverage + iou + float(contained) + 0.1/(1+distance)
    if distance <= config.MAX_DEFECT_DISTANCE_RATIO:
        return 0.2*(1-distance/config.MAX_DEFECT_DISTANCE_RATIO)
    return None


def associate_defects(onions, defects):
    assigned = {o["id"]: [] for o in onions}
    review = []
    for defect in defects:
        candidates = []
        for onion in onions:
            score = association_score(defect["box"], onion["box"])
            if score is not None:
                candidates.append({"onion_id": onion["id"], "score": float(score)})
        candidates.sort(key=lambda x: (-x["score"], x["onion_id"]))
        if not candidates:
            fallback_candidates = []
            dx1, dy1, dx2, dy2 = defect["box"]
            cx, cy = (dx1 + dx2) / 2, (dy1 + dy2) / 2
            for onion in onions:
                ox1, oy1, ox2, oy2 = onion["box"]
                scale = max(ox2 - ox1, oy2 - oy1)
                if scale <= 0:
                    continue
                distance_ratio = math.hypot(
                    cx - (ox1 + ox2) / 2,
                    cy - (oy1 + oy2) / 2,
                ) / scale
                if distance_ratio <= 1.25:
                    fallback_candidates.append(
                        {"onion_id": onion["id"], "distance_ratio": float(distance_ratio)}
                    )
            fallback_candidates.sort(key=lambda x: (x["distance_ratio"], x["onion_id"]))
            if not fallback_candidates:
                review.append({**defect, "reason": "unassigned", "candidates": []})
            elif (
                len(fallback_candidates) > 1
                and fallback_candidates[1]["distance_ratio"]
                - fallback_candidates[0]["distance_ratio"]
                <= config.ASSOCIATION_AMBIGUITY_MARGIN
            ):
                review.append(
                    {**defect, "reason": "ambiguous", "candidates": fallback_candidates}
                )
            else:
                nearest = fallback_candidates[0]
                assigned[nearest["onion_id"]].append(
                    {
                        **defect,
                        "association_score": None,
                        "association_method": "nearest_fallback",
                        "distance_ratio": nearest["distance_ratio"],
                    }
                )
        elif len(candidates) > 1 and candidates[0]["score"]-candidates[1]["score"] <= config.ASSOCIATION_AMBIGUITY_MARGIN:
            review.append({**defect, "reason": "ambiguous", "candidates": candidates})
        else:
            assigned[candidates[0]["onion_id"]].append(
                {**defect, "association_score": candidates[0]["score"]})
    return assigned, review


def analyze_image(image_path, *, reference_confirmed=False):
    result = new_result(image_path)
    result["reference_confirmed"] = bool(reference_confirmed)
    image, error = read_image(result["image"])
    if error:
        return failed_result(result, error["status"], error["error_code"], error["message"])
    try:
        # Decode once and infer exactly once per model for a valid image.
        measured = measure_image(result["image"], image=image)
        defects = detect_defects(image)
        result.update(
            all_defects_detected=defects,
            defect_detection_count=len(defects),
            detected_onion_count=measured.get(
                "detected_onion_count",
                measured.get("onion_count", 0),
            ),
            size_calibration=measured.get("reference"),
        )
        if not measured["success"]:
            result["review_defects"] = [
                {**defect, "reason": "segmentation_unavailable", "candidates": []}
                for defect in defects
            ]
            result["review_required"] = bool(defects)
            return failed_result(
                result,
                measured["status"],
                measured["error_code"],
                measured["message"],
            )

        reference = result["size_calibration"]
        effective_reference_confirmed = bool(reference_confirmed and reference is not None)
        result["reference_confirmed"] = effective_reference_confirmed
        if reference is not None:
            reference["physical_dimensions_confirmed"] = effective_reference_confirmed
        measurement_available = bool(
            effective_reference_confirmed
            and measured.get("measurement_available", reference is not None)
        )
        assigned, review = associate_defects(measured["onions"], defects)
        result.update(review_defects=review, review_required=bool(review))

        summary = result["summary"]
        for measured_onion in measured["onions"]:
            onion_defects = assigned[measured_onion["id"]]
            flags = {
                name: any(defect["class"] == name for defect in onion_defects)
                for name in config.SUPPORTED_DEFECTS
            }
            for name in config.SUPPORTED_DEFECTS:
                summary["defect_counts"][name] += int(flags[name])

            if measurement_available:
                diameter_mm = measured_onion["diameter_mm"]
                size_details = size_flags(diameter_mm)
                grade_result = classify_onion(diameter_mm, **flags)
                grade = None if review else grade_result.grade
                reason = (
                    "Unresolved defect association; review required"
                    if review
                    else grade_result.reason
                )
            else:
                diameter_mm = None
                size_details = {
                    "undersized": False,
                    "oversized": False,
                    "size_status": "unavailable_unverified",
                }
                grade = None
                reason = (
                    "Physical size and grade not assessed because the actual "
                    "50 x 50 mm reference was not detected and confirmed."
                )

            result["onions"].append(
                {
                    **measured_onion,
                    "diameter_mm": diameter_mm,
                    **size_details,
                    **flags,
                    "damaged": flags["double_split"],
                    "damage_scope": "double_split only",
                    "defects": onion_defects,
                    "grade": grade,
                    "reason": reason,
                }
            )

        result["onion_count"] = len(result["onions"])
        if not measurement_available:
            result.update(
                success=True,
                status="completed_without_size",
                message=(
                    "Inspection completed. Onion and defect detection are available; "
                    "physical size and grade were not assessed because the 50 x 50 mm "
                    "reference was not detected and confirmed."
                ),
                failure=None,
            )
            return result

        if review:
            return failed_result(
                result,
                "not_assessable",
                "defect_review_required",
                "Defects could not be assigned confidently. Measurements retained; grades withheld pending review.",
            )

        summary["assessed_onion_count"] = result["onion_count"]
        for onion in result["onions"]:
            summary[
                "grade_a_count" if onion["grade"] == "Grade A" else "urs_count"
            ] += 1
            summary["undersized_count"] += int(onion["undersized"])
            summary["oversized_count"] += int(onion["oversized"])
        for name in ("grade_a", "urs"):
            summary[name + "_percentage"] = round(
                100 * summary[name + "_count"] / result["onion_count"],
                2,
            )
        result.update(success=True, status="success", message="Assessment completed.")
        return result
    except Exception as exc:
        return failed_result(
            result,
            "error",
            "inference_exception",
            f"Assessment failed: {type(exc).__name__}: {exc}",
        )


def save_result(result, output_file=None):
    from reporting import save_reports
    return save_reports(result, output_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OnionAI offline image assessment")
    parser.add_argument("image", nargs="?")
    parser.add_argument("--output", help="JSON report path; HTML is saved alongside")
    parser.add_argument("--reference-confirmed", action="store_true", help="Declare that the actual 50 x 50 mm reference was used in this capture")
    args = parser.parse_args()
    result = analyze_image(args.image or input("Enter onion image path: "), reference_confirmed=args.reference_confirmed)
    paths = save_result(result, args.output)
    print(json.dumps(result, indent=2, allow_nan=False))
    print("Reports:", paths)


