"""Validate CEPA's provisional derived YOLO set; never promotes it to training."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_dataset import FOUR_NAMES, MANIFEST_FIELDS, read_csv  # noqa: E402


def phash(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
    dct = cv2.dct(np.float32(small))[:8, :8]
    bits = (dct > np.median(dct[1:, :])).astype(np.uint8).ravel()
    return int("".join(map(str, bits)), 2)


def verified_near_duplicate(a, b, sift, matcher):
    gray_a = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    ka, da = sift.detectAndCompute(gray_a, None)
    kb, db = sift.detectAndCompute(gray_b, None)
    if da is None or db is None:
        return False
    good = [m for pair in matcher.knnMatch(da, db, k=2)
            if len(pair) == 2 for m, n in [pair] if m.distance < .7*n.distance]
    if len(good) < 10:
        return False
    pa = np.float32([ka[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    pb = np.float32([kb[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    _, mask = cv2.findHomography(pa, pb, cv2.RANSAC, 5.0)
    return mask is not None and int(mask.sum()) >= 10 and float(mask.mean()) >= .55


def validate():
    manifest = read_csv(HERE / "FINAL_DATASET_MANIFEST.csv")
    decisions = read_csv(HERE / "CURATION_DECISIONS.csv")
    errors, warnings = [], []
    if len(manifest) != 955 or len({m["image_id"] for m in manifest}) != 955:
        errors.append("Manifest must contain 955 unique audited groups")
    if len(decisions) != 1035:
        errors.append("Decision CSV must contain 1035 image/class rows")
    candidates = [m for m in manifest if m["automated_group_status"] == "PROVISIONAL_STRUCTURE_CANDIDATE"]
    if any(m["training_eligible"] != "false" for m in manifest):
        errors.append("An unverified group was marked training eligible")
    images, hashes, seen_paths = {}, defaultdict(set), set()
    split_counts, class_counts = Counter(), defaultdict(Counter)
    quality_counts = Counter()
    for m in manifest:
        quality_counts.update(x for x in m["issue_flags"].split(";") if x)
        if m["automated_group_status"] == "QUARANTINED":
            image_path = HERE / m["quarantine_image_path"]
            if not m["quarantine_image_path"] or not image_path.is_file():
                errors.append(f"Missing quarantine image: {m['image_id']}")
            elif hashlib.sha256(image_path.read_bytes()).hexdigest() != m["source_sha256"]:
                errors.append(f"Quarantine image differs from source: {m['image_id']}")
            if m["quarantine_original_label_path"] and not (HERE / m["quarantine_original_label_path"]).is_file():
                errors.append(f"Missing quarantined original label: {m['image_id']}")
    for m in candidates:
        gid, split = m["image_id"], m["provisional_split"]
        if split not in {"train", "val", "test"}:
            errors.append(f"Invalid split: {gid}")
            continue
        image_path = HERE / m["provisional_image_path"]
        label_path = HERE / m["provisional_label_path"]
        for path in (image_path, label_path):
            if not path.is_file() or path in seen_paths:
                errors.append(f"Missing or reused image/label path: {path}")
            seen_paths.add(path)
        if not image_path.is_file() or not label_path.is_file():
            continue
        raw = image_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != m["source_sha256"]:
            errors.append(f"Source image bytes changed: {gid}")
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            errors.append(f"Cannot decode staged image: {gid}")
            continue
        h, w = image.shape[:2]
        if str(w) != m["width"] or str(h) != m["height"]:
            errors.append(f"Image dimensions differ from manifest: {gid}")
        labels = [line.split() for line in label_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not labels:
            errors.append(f"Empty staged label: {gid}")
        classes = set()
        for line in labels:
            if len(line) != 5:
                errors.append(f"Malformed staged label row: {gid}")
                continue
            try:
                cls = int(line[0]); x, y, bw, bh = map(float, line[1:])
            except ValueError:
                errors.append(f"Non-numeric staged label: {gid}")
                continue
            if cls not in range(4) or not all(math.isfinite(v) for v in (x, y, bw, bh)) or bw <= 0 or bh <= 0:
                errors.append(f"Invalid class/box: {gid}")
            if min(x-bw/2, y-bh/2) < -1e-8 or max(x+bw/2, y+bh/2) > 1+1e-8:
                errors.append(f"Staged box out of bounds: {gid}")
            classes.add(cls)
        if classes != {int(x) for x in m["class_ids_staging"].split(";") if x}:
            errors.append(f"Staged class set mismatch: {gid}")
        images[gid] = (split, image, phash(image))
        hashes[hashlib.sha256(raw).hexdigest()].add(split)
        split_counts[split] += 1
        for cls in classes:
            class_counts[cls][split] += 1
    if any(len(splits) > 1 for splits in hashes.values()):
        errors.append("Exact image-byte duplicate across splits")
    # Existing source-group clustering already used pHash + SIFT. This repeats
    # cross-split screening on staged representatives; it cannot prove unseen
    # same-session captures are independent.
    entries = list(images.items())
    sift = cv2.SIFT_create(nfeatures=600)
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    phash_candidates, verified = [], []
    for i, (gid_a, (split_a, image_a, hash_a)) in enumerate(entries):
        for gid_b, (split_b, image_b, hash_b) in entries[i+1:]:
            if split_a != split_b and (hash_a ^ hash_b).bit_count() <= 16:
                phash_candidates.append((gid_a, gid_b))
                if verified_near_duplicate(image_a, image_b, sift, matcher):
                    verified.append((gid_a, gid_b))
    if verified:
        errors.append(f"SIFT-verified cross-split near-duplicate pairs: {len(verified)}")
    if class_counts[1]["val"] == 0 or class_counts[1]["test"] == 0:
        warnings.append("Downy Mildew has no provisional validation and/or test example")
    if any(sum(class_counts[c].values()) < 20 for c in range(4)):
        warnings.append("At least one priority class has fewer than 20 staged groups")
    result = {"status": "STRUCTURAL_CHECKS_PASSED" if not errors else "STRUCTURAL_CHECKS_FAILED",
              "training_ready": False, "expert_confirmed_usable_unique": 0,
              "manifest_groups": len(manifest), "decision_rows": len(decisions),
              "provisional_groups": len(candidates), "split_counts": dict(split_counts),
              "class_split_counts": {FOUR_NAMES[c]: dict(class_counts[c]) for c in range(4)},
              "quality_flag_counts": dict(quality_counts),
              "cross_split_phash_candidates": len(phash_candidates),
              "cross_split_sift_verified_pairs": verified,
              "errors": errors, "warnings": warnings,
              "blocking_training_gates": ["No expert-confirmed disease identities or full-box completeness review",
                                           "Upstream image rights and capture-session provenance unverified",
                                           "Target of 1500 usable distinct originals not met",
                                           "Severe class imbalance in provisional staging"]}
    (HERE / "VALIDATION_RESULTS.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    report_path = HERE / "FINAL_DATASET_REPORT.md"
    text = report_path.read_text(encoding="utf-8")
    text = text.split("\n## Validation results\n")[0]
    text += "\n## Validation results\n\n"
    text += f"- Structural status: **{result['status']}**; training-ready: **no**.\n"
    text += f"- Missing/malformed/invalid/leakage errors: **{len(errors)}**.\n"
    text += f"- Cross-split pHash candidate pairs: **{len(phash_candidates)}**; SIFT-verified cross-split pairs: **{len(verified)}**.\n"
    text += "- Quality flag counts are in VALIDATION_RESULTS.json.\n\n"
    text += "| Provisional class | Train | Validation | Test | Total groups |\n| --- | ---: | ---: | ---: | ---: |\n"
    for c, name in enumerate(FOUR_NAMES):
        counts = class_counts[c]
        text += f"| {name} | {counts['train']} | {counts['val']} | {counts['test']} | {sum(counts.values())} |\n"
    text += "\nClass totals overlap where a single image has multiple annotated classes. None are expert-approved.\n\n"
    for warning in warnings:
        text += f"- Warning: {warning}.\n"
    for error in errors:
        text += f"- Error: {error}.\n"
    report_path.write_text(text, encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    validate()
