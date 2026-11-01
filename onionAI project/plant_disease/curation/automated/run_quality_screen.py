"""Read-only, reproducible quality triage of all CEPA plant-disease review groups.

Writes only under this `automated/` directory. Suggestions are not human
decisions, disease diagnoses, annotation corrections, or training approvals.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np


HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / "review"
PLANT = HERE.parents[1]
sys.path.insert(0, str(REVIEW))
from generate_review import APP, SCHOOL, CLASS_NAMES  # noqa: E402


OUTPUT_FIELDS = ["queue", "image_id", "class_id", "disease_class", "source_ids",
                 "suggested_decision", "evidence_level", "detected_issues", "reason",
                 "human_verification_required", "human_priority", "focused_human_review",
                 "original_reviewer_decision",
                 "image_path", "attribution", "license_declared"]
QUARANTINED = {2, 4, 6}


def image_metrics(image, t):
    h, w = image.shape[:2]
    scale = 640 / max(h, w)
    resized = cv2.resize(image, (max(1, round(w*scale)), max(1, round(h*scale))),
                         interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    green = ((hsv[:, :, 0] >= 30) & (hsv[:, :, 0] <= 95) &
             (hsv[:, :, 1] >= 35) & (hsv[:, :, 2] >= 30))
    return {"width": w, "height": h, "short_side": min(w, h),
            "laplacian_variance_640": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 3),
            "mean_gray": round(float(gray.mean()), 3),
            "std_gray": round(float(gray.std()), 3),
            "green_fraction": round(float(green.mean()), 4)}


def label_rows(data):
    text = data.decode("utf-8-sig", errors="replace")
    rows = [line.split() for line in text.splitlines() if line.split()]
    boxes, polygon_rows, malformed = [], 0, 0
    for parts in rows:
        if len(parts) == 5:
            try:
                c = int(parts[0]); vals = tuple(float(v) for v in parts[1:])
            except ValueError:
                malformed += 1; continue
            if c not in range(7) or not all(math.isfinite(v) for v in vals) or vals[2] <= 0 or vals[3] <= 0:
                malformed += 1; continue
            boxes.append((c, *vals))
        elif len(parts) >= 7 and len(parts) % 2 == 1:
            polygon_rows += 1
        else:
            malformed += 1
    return {"boxes": boxes, "polygon_rows": polygon_rows, "malformed_rows": malformed,
            "empty": not rows, "line_count": len(rows)}


def iou(a, b):
    x1 = max(a[1]-a[3]/2, b[1]-b[3]/2)
    y1 = max(a[2]-a[4]/2, b[2]-b[4]/2)
    x2 = min(a[1]+a[3]/2, b[1]+b[3]/2)
    y2 = min(a[2]+a[4]/2, b[2]+b[4]/2)
    inter = max(0, x2-x1) * max(0, y2-y1)
    union = a[3]*a[4] + b[3]*b[4] - inter
    return inter/union if union > 0 else 0


def image_quality_issues(m, t):
    issues = []
    if m["short_side"] < t["low_resolution_short_side_px"]:
        issues.append("low_resolution")
    if m["laplacian_variance_640"] < t["blur_laplacian_variance_640"]:
        issues.append("blur_proxy")
    if m["mean_gray"] < t["dark_mean_gray"] or m["mean_gray"] > t["bright_mean_gray"]:
        issues.append("poor_illumination_proxy")
    if m["std_gray"] < t["low_contrast_gray_std"]:
        issues.append("low_contrast_proxy")
    severe = (m["short_side"] < t["severe_low_resolution_short_side_px"] or
              m["mean_gray"] < t["severe_dark_mean_gray"] or
              m["mean_gray"] > t["severe_bright_mean_gray"] or
              (m["laplacian_variance_640"] < t["severe_blur_laplacian_variance_640"] and
               m["std_gray"] < t["low_contrast_gray_std"]))
    if severe:
        issues.append("severe_image_quality_proxy")
    if "blur_proxy" in issues or "low_resolution" in issues or "poor_illumination_proxy" in issues:
        issues.append("symptoms_may_be_unclear")
    return issues


def box_issues(boxes, image, metrics, t):
    issues = Counter()
    h, w = image.shape[:2]
    for c, x, y, bw, bh in boxes:
        area = bw*bh
        edges = (x-bw/2, y-bh/2, x+bw/2, y+bh/2)
        overflow = max(0, -edges[0], -edges[1], edges[2]-1, edges[3]-1)
        if overflow > t["minor_coordinate_overflow"]:
            issues["out_of_bounds_box"] += 1
        elif overflow > 0:
            issues["minor_coordinate_overflow"] += 1
        if area > t["large_box_area_fraction"]:
            issues["large_box"] += 1
        if area < t["small_box_area_fraction"] or min(bw*w, bh*h) < t["small_box_min_pixel_side"]:
            issues["small_box"] += 1
        # Conservative background *proxy*. Necrotic tissue can be brown, so this
        # flag can NEVER be used to delete or reject a box automatically.
        if area >= t["background_proxy_min_box_area_fraction"] and metrics["green_fraction"] >= t["background_proxy_min_frame_green_fraction"]:
            left = max(0, min(w-1, math.floor(edges[0]*w)))
            top = max(0, min(h-1, math.floor(edges[1]*h)))
            right = max(left+1, min(w, math.ceil(edges[2]*w)))
            bottom = max(top+1, min(h, math.ceil(edges[3]*h)))
            crop = image[top:bottom, left:right]
            if crop.size:
                hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
                green = ((hsv[:,:,0] >= 30) & (hsv[:,:,0] <= 95) &
                         (hsv[:,:,1] >= 35) & (hsv[:,:,2] >= 30))
                edges_crop = cv2.Canny(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), 80, 160)
                if (float(green.mean()) < t["background_proxy_max_box_green_fraction"] and
                    float((edges_crop > 0).mean()) < t["background_proxy_max_box_edge_fraction"]):
                    issues["background_like_box_proxy"] += 1
    for i, a in enumerate(boxes):
        for b in boxes[i+1:]:
            score = iou(a, b)
            if a[0] == b[0]:
                if score >= t["duplicate_box_iou"]:
                    issues["near_duplicate_same_class_boxes"] += 1
                elif score >= t["very_high_overlap_iou"]:
                    issues["very_high_same_class_overlap"] += 1
                elif score >= t["overlap_box_iou"]:
                    issues["same_class_overlap"] += 1
            elif score >= t["cross_class_overlap_iou"]:
                issues["cross_class_box_overlap"] += 1
    if len(boxes) >= t["dense_box_count"]:
        issues["dense_annotation_pattern"] += 1
    return issues


def suggest(row, group):
    issues = set(group["issues"])
    try:
        class_ids = {int(x) for x in row["class_id"].split(";")}
    except ValueError:
        class_ids = set()
    if class_ids & QUARANTINED:
        issues.add("quarantined_class")
    queue = row["queue"]
    if queue == "mixed-format":
        issues.add("mixed_detection_polygon_format")
    elif queue == "recoverability":
        issues.add("empty_or_polygon_only_label")
    # Separate *immediate ambiguous-case triage* from later recovery and
    # quarantined-class adjudication. Advisory flags are retained in CSV but
    # do not by themselves demand individual review now.
    ambiguous_geometry = {"conflicting_class_assignments", "cross_class_box_overlap",
                          "near_duplicate_same_class_boxes", "very_high_same_class_overlap",
                          "large_box", "background_like_box_proxy"}
    unclear_combination = "blur_proxy" in issues and "low_resolution" in issues
    if queue == "recoverability":
        category = "Needs correction"
        level = "high for missing/incompatible format; disease status unknown"
        reason = "Empty/polygon-only source needs separate recoverability adjudication; not a clean detection example."
        human = True
        priority = "deferred-recoverability"
    elif (class_ids & QUARANTINED) and not (issues & {"conflicting_class_assignments", "cross_class_box_overlap"}):
        category = "Requires human verification"
        level = "high for quarantine policy; disease identity not checked"
        reason = "Healthy/Rust/Xanthomonas is quarantined pending expert class-policy review."
        human = True
        priority = "deferred-quarantine"
    elif "severe_image_quality_proxy" in issues or "image_decode_failure" in issues:
        category = "Reject candidate"
        level = "low: severe proxy, visual confirmation needed"
        reason = "Severe image-quality/decode warning; inspect the original before rejecting."
        human = True
        priority = "immediate"
    elif issues & ambiguous_geometry or unclear_combination:
        category = "Requires human verification"
        level = "moderate for geometric/quality ambiguity; no disease certainty"
        reason = "Conflicting or borderline geometry/image evidence needs human inspection before correction."
        human = True
        priority = "immediate"
    elif queue == "mixed-format" or "malformed_label" in issues or "missing_label" in issues or "out_of_bounds_box" in issues:
        category = "Needs correction"
        level = "high for format/coordinate finding; no disease certainty"
        reason = "Label is missing, mixed, polygon-only, malformed, or outside accepted detection coordinates. No conversion or edit was made."
        human = True
        priority = "immediate"
    else:
        category = "Likely usable"
        level = "moderate for structural triage only; disease identity unverified"
        reason = ("No blocking structural/quality finding; advisory flags remain listed and require sampling. "
                  "Disease diagnosis was not checked.")
        human = False
        priority = "routine spot-check"
    return {"suggested_decision": category, "evidence_level": level,
            "detected_issues": "; ".join(sorted(issues)), "reason": reason,
            "human_verification_required": human, "human_priority": priority,
            "focused_human_review": priority == "immediate"}


def main():
    t = json.loads((HERE / "thresholds.json").read_text(encoding="utf-8"))
    expected_hashes = json.loads((REVIEW / "summary.json").read_text(encoding="utf-8"))["source_zip_sha256"]
    for source in (APP, SCHOOL):
        actual = hashlib.sha256(source.read_bytes()).hexdigest()
        if actual != expected_hashes[source.name]:
            raise RuntimeError(f"Source ZIP hash changed: {source.name}; do not continue")
    with (REVIEW / "queue_reviews.csv").open(encoding="utf-8-sig", newline="") as f:
        review_rows = list(csv.DictReader(f))
    main_manifest = json.loads((REVIEW / "manifest.json").read_text(encoding="utf-8"))["groups"]
    recover_manifest = json.loads((REVIEW / "recoverability_manifest.json").read_text(encoding="utf-8"))
    if len(review_rows) != 1035 or len(main_manifest) != 711 or len(recover_manifest) != 244:
        raise RuntimeError("Review inventory differs from approved 955-group baseline")
    groups = {}
    with zipfile.ZipFile(APP) as app, zipfile.ZipFile(SCHOOL) as school:
        zips = {"app": app, "school": school}
        for entry in main_manifest + recover_manifest:
            gid = entry["image_id"]
            copies = entry.get("all_copies") or entry["source_copies"]
            rep = entry["representative"]
            image_bytes = zips[rep["origin"]].read(rep["name"])
            image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            issues = Counter()
            metrics = None
            if image is None:
                issues["image_decode_failure"] += 1
            else:
                metrics = image_metrics(image, t)
                issues.update(image_quality_issues(metrics, t))
            label_details = []
            class_sets = set()
            representative_boxes = []
            for copy in copies:
                origin, name = copy["origin"], copy["name"]
                label = copy.get("label") or name.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt"
                z = zips[origin]
                if label not in z.namelist():
                    issues["missing_label"] += 1
                    parsed = {"boxes": [], "polygon_rows": 0, "malformed_rows": 0, "empty": True, "line_count": 0}
                else:
                    parsed = label_rows(z.read(label))
                if parsed["empty"]:
                    issues["empty_label"] += 1
                if parsed["polygon_rows"]:
                    issues["polygon_annotation_rows"] += parsed["polygon_rows"]
                    if parsed["boxes"]:
                        issues["mixed_detection_polygon_format"] += 1
                if parsed["malformed_rows"]:
                    issues["malformed_label"] += parsed["malformed_rows"]
                if parsed["boxes"]:
                    class_sets.add(tuple(sorted({b[0] for b in parsed["boxes"]})))
                if origin == "app" and image is not None:
                    # Geometry is checked on each app source copy, not on
                    # repeated School augmentations. Source copies can differ
                    # in size/crop, so decode each app copy for correct pixels.
                    copy_image = image if name == rep["name"] and origin == rep["origin"] else cv2.imdecode(
                        np.frombuffer(z.read(name), np.uint8), cv2.IMREAD_COLOR)
                    if copy_image is None:
                        issues["image_decode_failure"] += 1
                    else:
                        copy_metrics = metrics if copy_image is image else image_metrics(copy_image, t)
                        issues.update(box_issues(parsed["boxes"], copy_image, copy_metrics, t))
                if name == rep["name"] and origin == rep["origin"]:
                    representative_boxes = parsed["boxes"]
                label_details.append({"origin": origin, "image": name, "label": label,
                                      "valid_detection_boxes": len(parsed["boxes"]),
                                      "polygon_rows": parsed["polygon_rows"],
                                      "malformed_rows": parsed["malformed_rows"], "empty": parsed["empty"]})
            if len(class_sets) > 1:
                issues["conflicting_class_assignments"] += 1
            groups[gid] = {"image_id": gid, "queue": "recoverability" if "source_copies" in entry else
                           "main" if entry["selection_tier"] == "strict-format" else "mixed-format",
                           "source_ids": entry["source_ids"], "representative": rep,
                           "image_metrics": metrics, "issue_counts": dict(sorted(issues.items())),
                           "issues": sorted(issues), "label_details": label_details,
                           "representative_valid_boxes": len(representative_boxes),
                           "attribution": entry.get("attribution"),
                           "license_declared": entry.get("license_declared")}
    if len(groups) != 955:
        raise RuntimeError(f"Expected 955 groups; found {len(groups)}")
    (HERE / "group_findings.json").write_text(json.dumps({"threshold_version": t["version"],
                                                         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                                                         "groups": list(groups.values())}, indent=2), encoding="utf-8")
    suggestions = []
    for row in review_rows:
        group = groups[row["image_id"]]
        decision = suggest(row, group)
        suggestions.append({"queue": row["queue"], "image_id": row["image_id"],
                            "class_id": row["class_id"], "disease_class": row["disease_class"],
                            "source_ids": row["source_ids"], **{k: str(v).lower() if isinstance(v, bool) else v for k, v in decision.items()},
                            "original_reviewer_decision": row["reviewer_decision"],
                            "image_path": row["image_path"], "attribution": row["attribution"],
                            "license_declared": row["license_declared"]})
    with (HERE / "automated_suggestions.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, OUTPUT_FIELDS); writer.writeheader(); writer.writerows(suggestions)
    human = [r for r in suggestions if r["focused_human_review"] == "true"]
    with (HERE / "focused_human_queue.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, OUTPUT_FIELDS); writer.writeheader(); writer.writerows(human)
    deferred = [r for r in suggestions if r["human_priority"].startswith("deferred-")]
    with (HERE / "deferred_review_queue.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, OUTPUT_FIELDS); writer.writeheader(); writer.writerows(deferred)
    group_suggestions = defaultdict(list)
    for r in suggestions:
        group_suggestions[r["image_id"]].append(r)
    categories = ["Likely usable", "Needs correction", "Reject candidate", "Requires human verification"]
    precedence = {name: i for i, name in enumerate(categories)}
    group_category = {gid: max((r["suggested_decision"] for r in rows), key=lambda x: precedence[x])
                      for gid, rows in group_suggestions.items()}
    summary = {"processed_unique_groups": len(groups), "processed_review_rows": len(suggestions),
               "group_suggestion_counts": dict(Counter(group_category.values())),
               "row_suggestion_counts": dict(Counter(r["suggested_decision"] for r in suggestions)),
               "focused_human_review_groups": len({r["image_id"] for r in human}),
               "focused_human_review_rows": len(human),
               "deferred_review_groups": len({r["image_id"] for r in deferred}),
               "deferred_review_rows": len(deferred),
               "eventual_human_verification_groups": len({r["image_id"] for r in suggestions if r["human_verification_required"] == "true"}),
               "class_wise": {name: {"total_rows": sum(r["disease_class"] == name for r in suggestions),
                                     "likely_usable": sum(r["disease_class"] == name and r["suggested_decision"] == "Likely usable" for r in suggestions),
                                     "needs_correction": sum(r["disease_class"] == name and r["suggested_decision"] == "Needs correction" for r in suggestions),
                                     "reject_candidate": sum(r["disease_class"] == name and r["suggested_decision"] == "Reject candidate" for r in suggestions),
                                     "focused_human_rows": sum(r["disease_class"] == name and r["focused_human_review"] == "true" for r in suggestions),
                                     "human_verification_rows": sum(r["disease_class"] == name and r["human_verification_required"] == "true" for r in suggestions)}
                              for name in sorted({r["disease_class"] for r in suggestions})},
               "issue_group_counts": dict(Counter(issue for g in groups.values() for issue in g["issues"])),
               "human_decisions_preserved": dict(Counter(r["reviewer_decision"] or "blank" for r in review_rows)),
               "source_zip_sha256": expected_hashes,
               "threshold_version": t["version"]}
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_report(summary, t)
    print(json.dumps(summary, indent=2))


def write_report(summary, t):
    lines = ["# CEPA automated dataset curation — quality-screen report", "",
             "This is **automated triage, not annotation approval or disease diagnosis**. The original ZIPs, source labels, human review decisions, class mappings and models were not changed. Counts below are reproducible suggestions from `run_quality_screen.py` and `thresholds.json`.", "",
             "## Scope and result", "",
             f"- Processed **{summary['processed_unique_groups']} distinct visual groups** and **{summary['processed_review_rows']} class-review rows** across all three queues.",
             f"- **Immediate focused human-verification queue: {summary['focused_human_review_groups']} image groups / {summary['focused_human_review_rows']} rows.** These have conflicting/borderline geometry, mixed format, or compounded/severe quality warnings. This is the immediate triage workload, not the total eventual annotation workload.",
             f"- **Deferred recoverability/quarantine queue: {summary['deferred_review_groups']} groups / {summary['deferred_review_rows']} rows.** These are not approved or training-ready. In total, **{summary['eventual_human_verification_groups']} groups** still have an explicit eventual human-verification requirement, before any expert spot-check of likely usable rows.",
             "- Automated categories are suggestions only; they do not update `queue_reviews.csv`. Source licences remain publisher-declared CC BY 4.0 with upstream rights unverified.", "",
             "| Suggested category | Unique groups* | Review rows |", "| --- | ---: | ---: |"]
    for cat in ("Likely usable", "Needs correction", "Reject candidate", "Requires human verification"):
        lines.append(f"| {cat} | {summary['group_suggestion_counts'].get(cat,0)} | {summary['row_suggestion_counts'].get(cat,0)} |")
    lines += ["", "*Group category uses the most cautionary of its class-row suggestions. One multi-class group may have different row suggestions.", "",
              "## Class-wise row statistics", "",
              "| Class / hint | Rows | Likely usable | Needs correction | Reject candidate | Immediate human rows | Eventual human rows |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, c in summary["class_wise"].items():
        lines.append(f"| {name} | {c['total_rows']} | {c['likely_usable']} | {c['needs_correction']} | {c['reject_candidate']} | {c['focused_human_rows']} | {c['human_verification_rows']} |")
    lines += ["", "## Flagged group counts", "",
              "A group is counted once per issue type; issues overlap and are not confirmed errors.", "",
              "| Issue | Groups |", "| --- | ---: |"]
    for issue, count in sorted(summary["issue_group_counts"].items(), key=lambda x: (-x[1], x[0])):
        lines.append(f"| `{issue}` | {count} |")
    lines += ["", "## Configured thresholds", "",
              "All values are in `thresholds.json`. They are intentionally conservative review triggers, not validated quality cutoffs or disease-class accuracy estimates.", "",
              "| Threshold | Value |", "| --- | ---: |"]
    for key, value in t.items():
        if key not in ("description", "version"):
            lines.append(f"| `{key}` | {value} |")
    lines += ["", "## Method, limitations and recommended action", "",
              "- All source label rows were inspected per group/copy. Geometry flags use app source copies, not repeated School augmentations. Image blur/lighting/resolution use the chosen representative image. A different source copy might be clearer; inspect originals before rejection.",
              "- A high IoU is a *review flag*, not an automatic duplicate deletion: adjacent or nested symptoms can legitimately overlap. `background_like_box_proxy` uses green fraction plus low edge density and can falsely flag brown/necrotic tissue or soil; it never alone removes a box.",
              "- `symptoms_may_be_unclear` is an image-quality proxy only. No validated onion-disease classifier, pathology confirmation, or whole-plant detector was used. The tool cannot establish that a Botrytis/Downy/Purple/Stemphylium label is biologically correct. 'Likely usable' means **no immediate blocking flag under these triage rules**; advisory overlap, small-box, rounding, blur or resolution flags can still be present. It is not training-ready or disease-confirmed.",
              "- Healthy, Rust and Xanthomonas rows remain quarantined and require human/expert verification. Empty labels are not interpreted as healthy. Polygon-only/mixed labels are not converted into boxes. Original source attribution and licence declarations remain in both manifests and each suggestion row.",
              "- Review the focused queue first, especially class conflicts, cross-class overlaps, mixed/polygon/empty labels, severe quality and background-like boxes. Then have a pathology expert audit a representative, class-stratified sample of the 'Likely usable' set and inspect any disagreed cases. Do not use a suggested rejection or approval to mutate the dataset without a separate correction decision.",
              "- The historical 699-versus-697 strict-count discrepancy remains unresolved as documented in `../review/REVIEW_COUNT_RECONCILIATION.md`. The current run uses the fully inventoried 955-group review package.",
              "", "## Output files", "",
              "- `automated_suggestions.csv`: one suggestion per existing review row, separate from human decisions.",
              "- `focused_human_queue.csv`: immediate ambiguous-case rows only; `deferred_review_queue.csv`: recoverability/quarantined-class rows for a later expert phase.",
              "- `group_findings.json`: per-group measurements, source-label details and issue counts.",
              "- `summary.json`: dashboard statistics; `thresholds.json`: configurable rules; `run_quality_screen.py`: reproducible read-only implementation.",
              "", "**Approval gate:** no original data change, automated acceptance, annotation correction, dataset acquisition or model training occurred. Await approval before any such step.", ""]
    (HERE / "AUTOMATED_CURATION_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
