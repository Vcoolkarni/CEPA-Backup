"""Reproduce CEPA's non-destructive onion-disease visual review assets.

Reads the two original ZIPs in place. Writes only beside this script. No labels
are corrected and no review decision is assigned. Run with OnionAI's .venv.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import zipfile
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "data" / "source"
APP = SOURCE / "app_onion_disease.zip"
SCHOOL = SOURCE / "school_onion_disease.zip"
CLASS_NAMES = [
    "Botrytis Leaf Blight", "Downy Mildew", "Healthy", "Purple Blotch",
    "Rust", "Stemphylium Leaf Blight", "Xanthomonas Leaf Blight",
]
QUARANTINED = {2, 4, 6}
COLORS = ["#e53935", "#1e88e5", "#43a047", "#8e24aa", "#f4511e", "#00897b", "#6d4c41"]
FIELDS = [
    "image_id", "source", "source_image_ids", "source_splits", "disease_class_id",
    "disease_class", "annotation_count", "review_status", "issue_description",
    "reviewer_decision", "correction_notes", "attribution", "license_declared",
    "annotated_image", "contact_sheets",
]
RF_SUFFIX = re.compile(r"\.rf\.[0-9a-f]{32}$", re.I)


def source_id(name: str) -> str:
    return RF_SUFFIX.sub("", Path(name).stem).lower()


def parse_labels(data: bytes):
    rows = data.decode("utf-8-sig").splitlines()
    if not rows:
        return None
    boxes = []
    for row in rows:
        parts = row.split()
        if len(parts) != 5:
            return None
        try:
            c = int(parts[0])
            xywh = tuple(float(v) for v in parts[1:])
        except ValueError:
            return None
        if c not in range(7) or not all(math.isfinite(v) for v in xywh) or xywh[2] <= 0 or xywh[3] <= 0:
            return None
        boxes.append((c, *xywh))
    return boxes or None


def partial_labels(data: bytes):
    """Detection rows in a mixed polygon/detection label, review-only."""
    boxes = []
    for row in data.decode("utf-8-sig").splitlines():
        parts = row.split()
        if len(parts) != 5:
            continue
        try:
            c = int(parts[0]); xywh = tuple(float(v) for v in parts[1:])
        except ValueError:
            continue
        if c in range(7) and all(math.isfinite(v) for v in xywh) and xywh[2] > 0 and xywh[3] > 0:
            boxes.append((c, *xywh))
    return boxes or None


def members(z: zipfile.ZipFile, origin: str):
    names = set(z.namelist())
    result = defaultdict(list)
    for name in z.namelist():
        if not name.lower().endswith((".jpg", ".jpeg", ".png")) or "/images/" not in name:
            continue
        label = name.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt"
        raw = z.read(label) if label in names else b""
        box = parse_labels(raw) if raw else None
        partial = partial_labels(raw) if raw and box is None else None
        result[source_id(name)].append({"origin": origin, "name": name, "label": label,
                                         "boxes": box, "partial_boxes": partial,
                                         "split": name.split("/", 1)[0]})
    return result


def decoded(z, member):
    return cv2.imdecode(np.frombuffer(z.read(member["name"]), np.uint8), cv2.IMREAD_COLOR)


def small_gray(image):
    h, w = image.shape[:2]
    scale = min(1.0, 640 / max(h, w))
    return cv2.cvtColor(cv2.resize(image, (max(1, round(w * scale)), max(1, round(h * scale)))), cv2.COLOR_BGR2GRAY)


def d4_hash(gray):
    sq = cv2.resize(gray, (32, 32))
    variants = [np.rot90(sq, k) for k in range(4)] + [np.rot90(np.fliplr(sq), k) for k in range(4)]
    hashes = []
    for variant in variants:
        coeff = cv2.dct(np.asarray(variant, np.float32))[:8, :8].reshape(-1)
        bits = coeff > np.median(coeff[1:])
        hashes.append(np.packbits(bits.astype(np.uint8)).view(">u8")[0].byteswap())
    return np.array(hashes, np.uint64)


def overlap(a, b):
    x1 = max(a[1]-a[3]/2, b[1]-b[3]/2)
    y1 = max(a[2]-a[4]/2, b[2]-b[4]/2)
    x2 = min(a[1]+a[3]/2, b[1]+b[3]/2)
    y2 = min(a[2]+a[4]/2, b[2]+b[4]/2)
    inter = max(0, x2-x1) * max(0, y2-y1)
    union = a[3]*a[4] + b[3]*b[4] - inter
    return inter / union if union else 0


def draw_annotations(frame, boxes):
    h, w = frame.shape[:2]
    canvas = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    for c, x, y, bw, bh in boxes:
        x1, y1 = max(0, round((x-bw/2)*w)), max(0, round((y-bh/2)*h))
        x2, y2 = min(w-1, round((x+bw/2)*w)), min(h-1, round((y+bh/2)*h))
        draw.rectangle((x1, y1, x2, y2), outline=COLORS[c], width=max(2, round(min(w,h)/200)))
        label = f"{c}: {CLASS_NAMES[c]}"
        tw = draw.textbbox((0, 0), label, font=font)[2]
        ly = min(max(0, y1), max(0, h-14))
        draw.rectangle((x1, ly, min(w-1, x1+tw+5), min(h-1, ly+13)), fill=COLORS[c])
        draw.text((x1+2, ly+1), label, font=font, fill="white")
    return canvas


def main():
    with zipfile.ZipFile(APP) as app, zipfile.ZipFile(SCHOOL) as school:
        app_members = members(app, "app")
        school_members = members(school, "school")
        ids = sorted(app_members)
        if set(school_members) - set(app_members):
            raise RuntimeError("School has new source IDs; audit baseline changed")
        if len(ids) != 1149:
            raise RuntimeError(f"Expected 1149 source IDs, found {len(ids)}")
        # Match the audit's orientation-aware pHash candidate + SIFT/RANSAC link rule.
        grays, hashes = [], []
        for sid in ids:
            image = decoded(app, app_members[sid][0])
            if image is None:
                raise RuntimeError(f"Undecodable source image: {sid}")
            g = small_gray(image)
            grays.append(g)
            hashes.append(d4_hash(g))
        hashes = np.stack(hashes)
        parent = list(range(len(ids)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            a, b = find(a), find(b)
            if a != b:
                parent[max(a, b)] = min(a, b)

        sift = cv2.SIFT_create(nfeatures=600)
        matcher = cv2.BFMatcher(cv2.NORM_L2)
        features = {}
        candidate_count = link_count = 0
        for i in range(len(ids)):
            distance = np.bitwise_count(np.bitwise_xor(hashes[i, 0], hashes[i+1:])).min(axis=1)
            for offset in np.flatnonzero(distance <= 16):
                j = i + 1 + int(offset)
                candidate_count += 1
                for idx in (i, j):
                    if idx not in features:
                        features[idx] = sift.detectAndCompute(grays[idx], None)
                kp1, des1 = features[i]
                kp2, des2 = features[j]
                if des1 is None or des2 is None:
                    continue
                pairs = matcher.knnMatch(des1, des2, k=2)
                good = [m for pair in pairs if len(pair) == 2 for m, n in [pair] if m.distance < 0.7 * n.distance]
                if len(good) < 10:
                    continue
                p1 = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
                p2 = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
                _, mask = cv2.findHomography(p1, p2, cv2.RANSAC, 5.0)
                if mask is not None and int(mask.sum()) >= 10 and float(mask.mean()) >= 0.55:
                    union(i, j)
                    link_count += 1
        groups = defaultdict(list)
        for i, sid in enumerate(ids):
            groups[find(i)].append(sid)
        candidates = []
        for source_ids in groups.values():
            all_members = [m for sid in source_ids for m in app_members[sid] + school_members.get(sid, [])]
            strict = [m for m in all_members if m["boxes"]]
            reviewable = strict or [m for m in all_members if m["partial_boxes"]]
            if reviewable:
                candidates.append((source_ids, all_members, reviewable, bool(strict)))
        strict_count = sum(strict for _, _, _, strict in candidates)
        print(f"source_ids={len(ids)} phash_candidates={candidate_count} sift_links={link_count} groups={len(groups)} strict_groups={strict_count} reviewable_groups={len(candidates)}", flush=True)
        if len(groups) != 955 or strict_count != 697 or len(candidates) != 711:
            raise RuntimeError("Selection differs from verified local run; no review assets written. Investigate before proceeding.")

        old = {}
        sheet_path = HERE / "review_sheet.csv"
        if sheet_path.exists():
            with sheet_path.open(newline="", encoding="utf-8-sig") as f:
                old = {(r["image_id"], r["disease_class_id"]): r for r in csv.DictReader(f)}
        (HERE / "annotated").mkdir(parents=True, exist_ok=True)
        (HERE / "contact_sheets").mkdir(parents=True, exist_ok=True)
        rows, manifest, by_class = [], [], defaultdict(list)
        font = ImageFont.load_default()
        for source_ids, all_members, clean, strict in sorted(candidates, key=lambda x: x[0][0]):
            gid = "G" + hashlib.sha256("|".join(source_ids).encode()).hexdigest()[:12]
            box_for = lambda m: m["boxes"] or m["partial_boxes"] or []
            class_sets = {tuple(sorted({b[0] for b in box_for(m)})) for m in clean}
            classes = sorted({b[0] for m in clean for b in box_for(m)})
            splits = sorted({m["origin"] + ":" + m["split"] for m in all_members})
            issues = []
            if len(class_sets) > 1:
                issues.append("conflicting class sets across copies")
            if not strict:
                issues.append("mixed polygon/detection label; not format-clean, review only")
            if len({m["split"] for m in all_members}) > 1:
                issues.append("source group spans original splits")
            if classes and any(c in QUARANTINED for c in classes):
                issues.append("contains quarantined class")
            # Prefer an app original and the best available source resolution.
            options = [m for m in clean if m["origin"] == "app"] or clean
            ranked = []
            for m in options:
                image = decoded(app if m["origin"] == "app" else school, m)
                ranked.append((image.shape[0] * image.shape[1], m["name"], m, image))
            _, _, rep, frame = max(ranked, key=lambda r: (r[0], r[1]))
            h, w = frame.shape[:2]
            if min(w, h) < 224:
                issues.append("short side <224px; inspect quality")
            if max(w, h) / min(w, h) > 4:
                issues.append("extreme aspect ratio; inspect crop")
            if cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() < 30:
                issues.append("low sharpness heuristic; inspect focus")
            rep_boxes = box_for(rep)
            if any(overlap(a, b) > 0.8 for i, a in enumerate(rep_boxes) for b in rep_boxes[i+1:] if a[0] == b[0]):
                issues.append("same-class boxes overlap >0.8 IoU")
            if any(a[3] * a[4] > 0.5 for a in rep_boxes):
                issues.append("box covers >50% of image; inspect target extent")
            if len(rep_boxes) >= 25:
                issues.append("dense annotation (>=25 boxes)")
            canvas = draw_annotations(frame, rep_boxes)
            annotated = HERE / "annotated" / f"{gid}.jpg"
            canvas.save(annotated, quality=92)
            manifest.append({"image_id": gid, "source_ids": source_ids,
                             "representative": {"origin": rep["origin"], "name": rep["name"], "width": w, "height": h},
                             "all_copies": [{"origin": m["origin"], "name": m["name"], "split": m["split"],
                                             "classes": sorted({b[0] for b in m["boxes"]}) if m["boxes"] else []}
                                            for m in all_members],
                             "classes": classes, "issues": issues,
                             "selection_tier": "strict-format" if strict else "mixed-format-extra",
                             "attribution": ["Roboflow app-s6u4o/onion-disease-hmx1h-4gvff v1",
                                             "Roboflow school-0xa1n/onion-leaf-disease-eh38e v1"],
                             "license_declared": "CC BY 4.0 in export README; upstream rights unverified"})
            for c in classes:
                matching = [m for m in clean if any(b[0] == c for b in box_for(m))]
                chosen = next((m for m in matching if m["origin"] == "app"), matching[0])
                key = (gid, str(c))
                prior = old.get(key, {})
                row = {"image_id": gid, "source": rep["origin"], "source_image_ids": ";".join(source_ids),
                       "source_splits": ";".join(splits), "disease_class_id": str(c),
                       "disease_class": CLASS_NAMES[c],
                       "annotation_count": sum(b[0] == c for b in box_for(chosen)),
                       "review_status": prior.get("review_status", "Unreviewed"),
                       "issue_description": "; ".join(issues),
                       "reviewer_decision": prior.get("reviewer_decision", ""),
                       "correction_notes": prior.get("correction_notes", ""),
                       "attribution": "app-s6u4o/onion-disease-hmx1h-4gvff v1; school-0xa1n/onion-leaf-disease-eh38e v1",
                       "license_declared": "CC BY 4.0 (publisher declaration; upstream unverified)",
                       "annotated_image": f"annotated/{gid}.jpg", "contact_sheets": ""}
                rows.append(row)
                class_frame = decoded(app if chosen["origin"] == "app" else school, chosen)
                class_canvas = draw_annotations(class_frame, box_for(chosen))
                by_class[c].append((gid, class_canvas, issues, row))
        # Contact sheet tiles use the rendered, annotated representative. A row
        # still points to an individual full-resolution image for close review.
        tile_w, tile_h, cols, per_page = 340, 310, 4, 24
        for c, tiles in by_class.items():
            folder = HERE / "contact_sheets" / f"{c}_{CLASS_NAMES[c].lower().replace(' ', '_')}"
            folder.mkdir(exist_ok=True)
            for page_start in range(0, len(tiles), per_page):
                batch = tiles[page_start:page_start+per_page]
                sheet = Image.new("RGB", (tile_w*cols, tile_h*math.ceil(len(batch)/cols)), "white")
                d = ImageDraw.Draw(sheet)
                filename = f"sheet_{page_start//per_page+1:03d}.jpg"
                rel = f"contact_sheets/{folder.name}/{filename}"
                for idx, (gid, img, issues, row) in enumerate(batch):
                    x0, y0 = (idx % cols)*tile_w, (idx // cols)*tile_h
                    img.thumbnail((tile_w-12, tile_h-60))
                    sheet.paste(img, (x0+(tile_w-img.width)//2, y0+6))
                    d.text((x0+6, y0+tile_h-49), f"{gid}  boxes={row['annotation_count']}", fill="black", font=font)
                    d.text((x0+6, y0+tile_h-32), "FLAGS: " + (str(len(issues)) if issues else "0") + "  " + CLASS_NAMES[c], fill=COLORS[c], font=font)
                    row["contact_sheets"] = rel
                sheet.save(folder / filename, quality=88)
        with sheet_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        (HERE / "manifest.json").write_text(json.dumps({"audit_baseline": "DATASET_AUDIT.md 2026-10-31",
                                                    "unique_review_groups": len(candidates),
                                                    "candidate_pairs": candidate_count, "verified_links": link_count,
                                                    "groups": manifest}, indent=2), encoding="utf-8")
        metadata = {}
        for origin, z in (("app", app), ("school", school)):
            metadata[origin] = {name: z.read(name).decode("utf-8", errors="replace")
                                for name in ("README.dataset.txt", "README.roboflow.txt", "data.yaml")
                                if name in z.namelist()}
        (HERE / "source_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        summary = {"unique_groups": len(candidates), "strict_format_groups": strict_count,
                   "mixed_format_extra_groups": len(candidates)-strict_count,
                   "audit_report_format_valid_groups": 699, "selection_discrepancy_requires_reconciliation": True,
                   "csv_rows": len(rows),
                   "class_group_counts": {CLASS_NAMES[c]: len(by_class[c]) for c in range(7)},
                   "contact_sheets": sum(math.ceil(len(v)/per_page) for v in by_class.values()),
                   "annotated_images": len(candidates), "auto_approved": 0,
                   "source_zip_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (APP, SCHOOL)}}
        (HERE / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
