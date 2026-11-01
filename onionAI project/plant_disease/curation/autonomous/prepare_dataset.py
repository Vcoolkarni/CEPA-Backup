"""Non-destructive CEPA plant-disease curation and provisional YOLO staging.

KEEP means structurally suitable *candidate*, never pathology approval. All
unverified disease identities remain held from training. The two source ZIPs,
human decision CSVs, existing models, and original annotations are read-only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLANT = HERE.parents[1]
REVIEW = PLANT / "curation" / "review"
AUTOMATED = PLANT / "curation" / "automated"
sys.path.insert(0, str(AUTOMATED))
from run_quality_screen import APP, SCHOOL, CLASS_NAMES, label_rows  # noqa: E402

PRIORITY = {0: 0, 1: 1, 3: 2, 5: 3}
FOUR_NAMES = [CLASS_NAMES[i] for i in PRIORITY]
PILOT_NOTES = {
    "G2bac19445b50": ("NEEDS_EXPERT_REVIEW", "Different source copies/class rows; dense nested boxes on leaf. Class identity and targets need adjudication.", "high for class conflict; no disease certainty"),
    "G4a057181def9": ("NEEDS_EXPERT_REVIEW", "Several broad and overlapping boxes include leaf and background; distinct symptom targets are unclear.", "moderate for geometry; no disease certainty"),
    "G8889ea657ed8": ("CORRECT", "One large box includes much of the hand/background while smaller regions are marked; box target needs manual retightening.", "high for oversized geometry; no disease certainty"),
    "Gf4acdda757e2": ("NEEDS_EXPERT_REVIEW", "Field image has many small and nested boxes; individual targets cannot be confirmed at montage scale.", "moderate for geometry; no disease certainty"),
    "G9a049e99ea26": ("NEEDS_EXPERT_REVIEW", "Close crop has low detail and several marked specks; symptom identity and box usefulness are uncertain.", "moderate for image quality; no disease certainty"),
    "G7ee6b0765896": ("NEEDS_EXPERT_REVIEW", "Source class conflict includes a quarantined class; multiple broad/nested regions need expert comparison.", "high for class conflict; no disease certainty"),
    "Ge61325c961a3": ("NEEDS_EXPERT_REVIEW", "Multiple same-class boxes substantially overlap a single narrow leaf region; distinct targets unclear.", "moderate for geometry; no disease certainty"),
    "Ge0f956943f81": ("NEEDS_EXPERT_REVIEW", "Boxes cover large portions of a cropped leaf and overlap; target extent needs review.", "moderate for geometry; no disease certainty"),
    "G3a8cbd8f6139": ("NEEDS_EXPERT_REVIEW", "Many small/nested boxes on one leaf region; verify distinct targets and legibility.", "moderate for geometry; no disease certainty"),
    "Ga3af093d8233": ("NEEDS_EXPERT_REVIEW", "Small, low-detail plant image; marked regions cannot be validated confidently from current evidence.", "moderate for image quality; no disease certainty"),
    "G92e1139111b8": ("NEEDS_EXPERT_REVIEW", "Class assignments differ across source copies; annotated view shows limited regions on a larger damaged leaf.", "high for class conflict; no disease certainty"),
    "G53303fb89425": ("NEEDS_EXPERT_REVIEW", "Several nested boxes target an apparently continuous leaf patch; duplicate versus distinct target unclear.", "moderate for geometry; no disease certainty"),
    "G5d2639bd632a": ("NEEDS_EXPERT_REVIEW", "Visible colored patches and multiple tiny boxes; size/target warnings require box-level review.", "moderate for geometry; no disease certainty"),
    "G940ce95414bf": ("NEEDS_EXPERT_REVIEW", "Small peripheral boxes may not be legible or related to central marked region.", "moderate for geometry; no disease certainty"),
    "G0820ca4db31b": ("KEEP", "Single narrow box follows a visible leaf discoloration; no automated box-geometry warning, but image is low detail.", "moderate for structural geometry only; no disease certainty"),
    "G261a17840b16": ("NEEDS_EXPERT_REVIEW", "Multiple source class assignments include quarantined labels; cannot resolve by visual appearance alone.", "high for class conflict; no disease certainty"),
    "G1ad959e94e66": ("KEEP", "The displayed box follows a visible elongated leaf region; quality flag remains and class identity is unverified.", "moderate for structural geometry only; no disease certainty"),
    "G29babb7c1615": ("NEEDS_EXPERT_REVIEW", "Large box covers most of a damaged leaf; policy must decide continuous region versus broad whole-leaf target.", "moderate for geometry; no disease certainty"),
    "G3f3483e7f967": ("NEEDS_EXPERT_REVIEW", "Field scene has tiny/mixed-format annotations; polygon and detection rows need separate adjudication.", "high for format ambiguity; no disease certainty"),
    "G2519109cdae3": ("CORRECT", "One box appears aligned to a lesion but another visible discolored region is unboxed; completeness needs manual review.", "moderate for completeness; no disease certainty"),
}
BLOCKING = {"conflicting_class_assignments", "cross_class_box_overlap", "near_duplicate_same_class_boxes",
            "very_high_same_class_overlap", "same_class_overlap", "large_box", "small_box",
            "background_like_box_proxy", "dense_annotation_pattern", "empty_label", "missing_label",
            "polygon_annotation_rows", "mixed_detection_polygon_format", "malformed_label",
            "out_of_bounds_box", "severe_image_quality_proxy", "image_decode_failure",
            "low_resolution", "blur_proxy", "poor_illumination_proxy", "low_contrast_proxy",
            "symptoms_may_be_unclear"}
DECISION_FIELDS = ["queue", "image_id", "class_id", "disease_class", "automated_decision",
                   "geometry_confidence", "disease_identity", "training_eligible", "reason", "issue_flags",
                   "human_decision_preserved", "pilot_visual_review", "source_ids"]
MANIFEST_FIELDS = ["image_id", "queue", "automated_group_status", "training_eligible", "provisional_split",
                   "class_ids_original", "class_ids_staging", "source_ids", "source_origin", "source_member",
                   "source_sha256", "width", "height", "issue_flags", "human_decisions",
                   "attribution", "license_declared", "derived_label_path", "provisional_image_path",
                   "provisional_label_path", "quarantine_image_path", "quarantine_original_label_path", "reason"]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def safe_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"Derived output differs on rerun: {path}")
    else:
        path.write_bytes(data)


def parse_ids(text):
    try:
        return {int(value.strip()) for value in text.split(";")}
    except ValueError:
        return set()


def split_for(gid):
    value = int(hashlib.sha256(gid.encode("utf-8")).hexdigest()[:12], 16) / 16**12
    return "train" if value < .8 else "val" if value < .9 else "test"


def classify(row, group):
    gid = row["image_id"]
    flags = set(group["issues"])
    ids = parse_ids(row["class_id"])
    if gid in PILOT_NOTES:
        status, reason, confidence = PILOT_NOTES[gid]
        if ids - PRIORITY.keys():
            status = "NEEDS_EXPERT_REVIEW"
            reason += " Quarantined class ID present."
        return status, reason, confidence, True
    if row["queue"] == "recoverability":
        return "NEEDS_EXPERT_REVIEW", "Empty/polygon-only label; no validated detection target or negative-class meaning.", "high for format state; no disease certainty", False
    if not ids or ids - PRIORITY.keys():
        return "NEEDS_EXPERT_REVIEW", "Class is missing, composite, or quarantined; no silent remapping.", "high for class-policy hold; no disease certainty", False
    if "image_decode_failure" in flags and group["image_metrics"] is None:
        return "REJECT", "Representative cannot decode; inspect alternate copies before permanent exclusion.", "high for decode failure; no disease certainty", False
    if flags & BLOCKING or row["queue"] == "mixed-format":
        if flags <= {"minor_coordinate_overflow"}:
            return "CORRECT", "Only a minor coordinate-edge overflow is flagged; clip a derived label, retaining the source.", "high for numeric correction; no disease certainty", False
        return "NEEDS_EXPERT_REVIEW", "Quality, box-target, class-consistency or format flags require visual/expert adjudication; no automatic removal.", "moderate for triage; no disease certainty", False
    if flags == {"minor_coordinate_overflow"}:
        return "CORRECT", "Minor coordinate-edge overflow can be clipped in a derived label.", "high for numeric correction; no disease certainty", False
    return "KEEP", "No blocking structural flag under the existing checks; disease identity and provenance remain unverified.", "moderate for structure only; no disease certainty", False


def corrected_label(boxes):
    """Clip only tiny normalized edge overflow; never alter classes or add boxes."""
    out, changed = [], False
    for cls, x, y, w, h in boxes:
        l, t, r, b = x-w/2, y-h/2, x+w/2, y+h/2
        overflow = max(0.0, -l, -t, r-1, b-1)
        if overflow > .001:
            raise ValueError("Beyond minor coordinate-overflow policy")
        nl, nt, nr, nb = max(0., l), max(0., t), min(1., r), min(1., b)
        if nr <= nl or nb <= nt:
            raise ValueError("Box vanishes after clipping")
        changed |= overflow > 0
        out.append((cls, (nl+nr)/2, (nt+nb)/2, nr-nl, nb-nt))
    return out, changed


def label_text(boxes, remap=False):
    return "".join(f"{PRIORITY[c] if remap else c} {x:.10f} {y:.10f} {w:.10f} {h:.10f}\n"
                   for c, x, y, w, h in boxes).encode("utf-8")


def main():
    expected = json.loads((REVIEW / "summary.json").read_text(encoding="utf-8"))["source_zip_sha256"]
    for path in (APP, SCHOOL):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[path.name]:
            raise RuntimeError(f"Original source ZIP hash mismatch: {path.name}")
    findings = {g["image_id"]: g for g in json.loads((AUTOMATED / "group_findings.json").read_text(encoding="utf-8"))["groups"]}
    human = read_csv(REVIEW / "queue_reviews.csv")
    pilot_human = read_csv(AUTOMATED / "pilot_review" / "pilot_reviews.csv")
    if len(findings) != 955 or len(human) != 1035 or len(pilot_human) != 24:
        raise RuntimeError("Existing inventory changed; reconcile before curating")
    by_group = defaultdict(list)
    for row in human:
        by_group[row["image_id"]].append(row)
    pilot_ids = {x["image_id"] for x in json.loads((AUTOMATED / "pilot_review" / "pilot_queue.json").read_text(encoding="utf-8"))}
    if set(PILOT_NOTES) != pilot_ids:
        raise RuntimeError("Pilot visual notes do not cover exactly the 20 selected groups")
    decisions, manifests, pilot_rows = [], [], []
    with zipfile.ZipFile(APP) as app, zipfile.ZipFile(SCHOOL) as school:
        archives = {"app": app, "school": school}
        for gid in sorted(findings):
            group = findings[gid]
            rep = group["representative"]
            image = archives[rep["origin"]].read(rep["name"])
            label_member = rep["name"].replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt"
            parsed = label_rows(archives[rep["origin"]].read(label_member)) if label_member in archives[rep["origin"]].namelist() else None
            group_rows = by_group[gid]
            statuses = []
            for row in group_rows:
                status, reason, confidence, visually_checked = classify(row, group)
                statuses.append(status)
                record = {"queue": row["queue"], "image_id": gid, "class_id": row["class_id"],
                          "disease_class": row["disease_class"], "automated_decision": status,
                          "geometry_confidence": confidence, "disease_identity": "UNVERIFIED",
                          "training_eligible": "false", "reason": reason,
                          "issue_flags": ";".join(sorted(group["issues"])),
                          "human_decision_preserved": row["reviewer_decision"],
                          "pilot_visual_review": str(visually_checked).lower(),
                          "source_ids": ";".join(group["source_ids"])}
                decisions.append(record)
                if visually_checked:
                    pilot_rows.append(record)
            all_ids = {c for row in group_rows for c in parse_ids(row["class_id"])}
            valid_rep = (parsed is not None and parsed["boxes"] and not parsed["polygon_rows"] and
                         not parsed["malformed_rows"] and not parsed["empty"])
            derived = ""
            provisional_image = provisional_label = split = ""
            structural_candidate = (group_rows and all(s in {"KEEP", "CORRECT"} for s in statuses)
                                    and all_ids and all_ids <= PRIORITY.keys() and valid_rep)
            if valid_rep and all(c in PRIORITY for c, *_ in parsed["boxes"]):
                try:
                    boxes, changed = corrected_label(parsed["boxes"])
                    if changed:
                        target = HERE / "derived_corrections" / "labels" / f"{gid}.txt"
                        safe_write(target, label_text(boxes))
                        derived = str(target.relative_to(HERE))
                    if structural_candidate:
                        split = split_for(gid)
                        ext = Path(rep["name"]).suffix.lower()
                        image_path = HERE / "provisional_yolo" / "images" / split / f"{gid}{ext}"
                        label_path = HERE / "provisional_yolo" / "labels" / split / f"{gid}.txt"
                        safe_write(image_path, image)
                        safe_write(label_path, label_text(boxes, remap=True))
                        provisional_image = str(image_path.relative_to(HERE))
                        provisional_label = str(label_path.relative_to(HERE))
                except ValueError:
                    structural_candidate = False
            status = "PROVISIONAL_STRUCTURE_CANDIDATE" if structural_candidate else "QUARANTINED"
            quarantine_image = quarantine_label = ""
            if not structural_candidate:
                ext = Path(rep["name"]).suffix.lower()
                q_image = HERE / "quarantine" / "images" / f"{gid}{ext}"
                safe_write(q_image, image)
                quarantine_image = str(q_image.relative_to(HERE))
                if label_member in archives[rep["origin"]].namelist():
                    q_label = HERE / "quarantine" / "original_labels" / f"{gid}.txt"
                    safe_write(q_label, archives[rep["origin"]].read(label_member))
                    quarantine_label = str(q_label.relative_to(HERE))
            manifests.append({"image_id": gid, "queue": group["queue"], "automated_group_status": status,
                              "training_eligible": "false", "provisional_split": split,
                              "class_ids_original": ";".join(map(str, sorted(all_ids))),
                              "class_ids_staging": ";".join(map(str, sorted(PRIORITY[c] for c in all_ids))) if all_ids <= PRIORITY.keys() else "",
                              "source_ids": ";".join(group["source_ids"]), "source_origin": rep["origin"],
                              "source_member": rep["name"], "source_sha256": hashlib.sha256(image).hexdigest(),
                              "width": (group["image_metrics"] or {}).get("width", ""),
                              "height": (group["image_metrics"] or {}).get("height", ""),
                              "issue_flags": ";".join(sorted(group["issues"])),
                              "human_decisions": ";".join(sorted({r["reviewer_decision"] for r in group_rows if r["reviewer_decision"]})),
                              "attribution": "; ".join(group["attribution"]) if isinstance(group["attribution"], list) else group["attribution"],
                              "license_declared": group["license_declared"],
                              "derived_label_path": derived,
                              "provisional_image_path": provisional_image,
                              "provisional_label_path": provisional_label,
                              "quarantine_image_path": quarantine_image,
                              "quarantine_original_label_path": quarantine_label,
                              "reason": "Unverified class identity and upstream image rights; no pathology approval"})
    write_csv(HERE / "CURATION_DECISIONS.csv", DECISION_FIELDS, decisions)
    write_csv(HERE / "pilot_automated_assessment.csv", DECISION_FIELDS, pilot_rows)
    write_csv(HERE / "FINAL_DATASET_MANIFEST.csv", MANIFEST_FIELDS, manifests)
    write_csv(HERE / "quarantine" / "manifest.csv", MANIFEST_FIELDS,
              [m for m in manifests if m["automated_group_status"] == "QUARANTINED"])
    yaml = ("# PROVISIONAL ONLY — NOT TRAINING READY: disease identities and upstream rights unverified\n"
            "path: ./provisional_yolo\ntrain: images/train\nval: images/val\ntest: images/test\n"
            "names:\n" + "".join(f"  {i}: {name}\n" for i, name in enumerate(FOUR_NAMES)))
    safe_write(HERE / "DATASET.yaml", yaml.encode("utf-8"))
    counts = Counter(r["automated_decision"] for r in decisions)
    candidates = [m for m in manifests if m["automated_group_status"] == "PROVISIONAL_STRUCTURE_CANDIDATE"]
    class_counts = Counter(c for m in candidates for c in m["class_ids_staging"].split(";") if c)
    split_counts = Counter(m["provisional_split"] for m in candidates)
    quarantined = len(manifests) - len(candidates)
    report = ["# CEPA plant-disease final dataset status", "",
              "**Not training-ready.** Automated geometric screening and pilot visual inspection cannot verify disease identity, complete symptom annotation, source capture independence, or upstream photograph rights. No expert-confirmed positive examples are recorded. The YOLO directory is a **provisional staging set**, not an approved training set.", "",
              "## Reconciled local inventory", "",
              f"- Distinct audited visual groups: **{len(manifests)}** (not guaranteed independent camera captures).",
              f"- Image/class decision rows: **{len(decisions)}**; pilot visual rows: **{len(pilot_rows)}** across 20 groups.",
              f"- Structurally staged groups: **{len(candidates)}**; quarantined groups: **{quarantined}**.",
              "- Expert-confirmed, training-usable unique originals: **0 verified**. This is an evidence count, not a claim that every other image is bad.",
              "- Shortfall to 1,500 expert-confirmed usable originals: **at least 1,500** on present evidence. Even the optimistic 955 visual groups are at least 545 short before exclusions; the historical 699 format-valid candidates are at least 801 short.", "",
              "## Automated decisions", ""]
    report += [f"- {status}: {counts.get(status, 0)} rows" for status in ("KEEP", "CORRECT", "REJECT", "NEEDS_EXPERT_REVIEW")]
    report += ["", "## Provisional staging counts (not approved)", "",
               *(f"- {name}: {class_counts.get(str(i), 0)} groups" for i, name in enumerate(FOUR_NAMES)),
               f"- Train / validation / test: {split_counts.get('train',0)} / {split_counts.get('val',0)} / {split_counts.get('test',0)} groups.", "",
               "Source copies and verified near-duplicates are kept under one audited group ID. Split assignment hashes that ID; no group is assigned to multiple splits. Residual unrecognized near-duplicates and same-capture sessions remain possible.", "",
               "## Corrections and limits", "",
               f"- Derived labels with only <=0.001 normalized coordinate-edge clipping: {sum(bool(m['derived_label_path']) for m in manifests)}. Source labels remain untouched.",
               "- Overlap, broad/tiny boxes, mixed polygon files, empty labels, class conflicts and poor-quality proxies are **not** deleted or automatically fixed. They remain in the manifest and quarantine report.",
               "- The original 699-versus-697 strict-format count discrepancy remains documented in REVIEW_COUNT_RECONCILIATION.md; this run uses the reproducible 955-group inventory.",
               "- Both ZIP hashes were verified against review/summary.json. Publisher-declared CC BY 4.0 is recorded, but upstream image rights are unverified. No external dataset was downloaded or counted. Research leads and licensing cautions are in PUBLIC_SOURCE_CANDIDATES.md.",
               "- The pilot showed nested/broad boxes and class conflicts; automated review was made conservative. No disease classifier or pathologist assessment was available.",
               "", "## Training gate", "",
               "Do not train from DATASET.yaml yet. Resolve class identity, annotation completeness, rights, and capture provenance; then promote approved groups in a separate signed manifest and rerun validation. No training command is provided while this gate fails."]
    (HERE / "FINAL_DATASET_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    quarantine = ["# CEPA plant-disease quarantine", "",
                  f"{quarantined} groups were not structurally staged. The {len(candidates)} staged groups are **also held from training** pending identity, annotation-completeness, provenance and rights verification.", "",
                  "| Source queue | Quarantined groups |", "| --- | ---: |",
                  *(f"| {queue} | {sum(m['queue'] == queue and m['automated_group_status'] == 'QUARANTINED' for m in manifests)} |" for queue in ("main", "mixed-format", "recoverability")),
                  "", "No image was automatically declared unusable solely from blur, size, overlap or lighting proxies. Automated REJECT rows: " + str(counts.get("REJECT", 0)) + ".", "",
                  "The 244 recoverability groups comprise 183 empty-only and 61 polygon-only groups in the existing queue summary. Empty does not mean healthy; polygon rows were not converted. Both require annotation adjudication before training use.", "",
                  "See FINAL_DATASET_MANIFEST.csv for every group, source copy, flags and disposition. No source sample was deleted.", "",
                  "## Expert-dependent issues", "",
                  "- Resolve conflicting disease labels among source copies; no majority vote or silent remap.",
                  "- Review every mixed/polygon-only and empty label before converting or treating it as a negative.",
                  "- Adjudicate nested/broad/tiny boxes and completeness of all visible symptom regions.",
                  "- Verify Healthy, Rust and Xanthomonas independently; they are not four-class positives.",
                  "- Verify publisher licence and upstream photograph rights and collect capture/session provenance.",
                  "- Review quality-proxy flags visually; blur and background heuristics alone do not justify rejection."]
    (HERE / "QUARANTINE_REPORT.md").write_text("\n".join(quarantine) + "\n", encoding="utf-8")
    print(json.dumps({"visual_groups": len(manifests), "decision_rows": len(decisions),
                      "pilot_rows": len(pilot_rows), "staged_groups": len(candidates),
                      "quarantined_groups": quarantined, "decision_counts": counts,
                      "split_counts": split_counts, "class_counts": class_counts}, indent=2))


if __name__ == "__main__":
    main()
