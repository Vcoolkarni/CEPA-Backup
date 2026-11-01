"""Build the three non-destructive CEPA visual-review queues.

Reads source ZIPs and the existing 711-group review package. Never writes source
images/labels or changes an existing human review decision.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from generate_review import APP, SCHOOL, CLASS_NAMES, HERE, decoded, d4_hash, members, small_gray


ROOT = HERE
FIELDS = ["queue", "image_id", "class_id", "disease_class", "source_ids", "source",
          "annotation_count", "issue_description", "image_path", "contact_sheet",
          "attribution", "license_declared", "review_status", "reviewer_decision",
          "reviewer", "reviewer_notes", "correction_requirements", "reviewed_at"]
DECISION_FIELDS = ("review_status", "reviewer_decision", "reviewer", "reviewer_notes",
                   "correction_requirements", "reviewed_at")


def cluster_source_ids(app, app_members):
    ids = sorted(app_members)
    if len(ids) != 1149:
        raise RuntimeError(f"Expected 1,149 source IDs, got {len(ids)}")
    gray, hashes = [], []
    for sid in ids:
        image = decoded(app, app_members[sid][0])
        if image is None:
            raise RuntimeError(f"Cannot decode {sid}")
        g = small_gray(image)
        gray.append(g)
        hashes.append(d4_hash(g))
    hashes = np.stack(hashes)
    parent = list(range(len(ids)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sift = cv2.SIFT_create(nfeatures=600)
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    features = {}
    links = 0
    for i in range(len(ids)):
        distance = np.bitwise_count(np.bitwise_xor(hashes[i, 0], hashes[i+1:])).min(axis=1)
        for offset in np.flatnonzero(distance <= 16):
            j = i + 1 + int(offset)
            for k in (i, j):
                if k not in features:
                    features[k] = sift.detectAndCompute(gray[k], None)
            k1, d1 = features[i]
            k2, d2 = features[j]
            if d1 is None or d2 is None:
                continue
            good = [m for pair in matcher.knnMatch(d1, d2, k=2)
                    if len(pair) == 2 for m, n in [pair] if m.distance < .7*n.distance]
            if len(good) < 10:
                continue
            p1 = np.float32([k1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
            p2 = np.float32([k2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
            _, mask = cv2.findHomography(p1, p2, cv2.RANSAC, 5.0)
            if mask is not None and int(mask.sum()) >= 10 and float(mask.mean()) >= .55:
                a, b = find(i), find(j)
                if a != b:
                    parent[max(a, b)] = min(a, b)
                links += 1
    groups = defaultdict(list)
    for i, sid in enumerate(ids):
        groups[find(i)].append(sid)
    if len(groups) != 955 or links != 257:
        raise RuntimeError(f"Cluster mismatch: {len(groups)} groups / {links} links")
    return list(groups.values())


def label_state(z, member):
    raw = z.read(member["label"]).decode("utf-8-sig")
    rows = [r.split() for r in raw.splitlines() if r.split()]
    if not rows:
        return "empty", [], []
    polygons = []
    for row in rows:
        if len(row) > 5 and len(row) % 2 == 1:
            try:
                c = int(row[0]); coords = [float(x) for x in row[1:]]
            except ValueError:
                continue
            if c in range(7) and len(coords) >= 6 and all(math.isfinite(v) for v in coords):
                polygons.append((c, coords))
    return "polygon-only", polygons, rows


def render_recoverability(frame, polygons):
    h, w = frame.shape[:2]
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for c, coords in polygons:
        points = [(round(x*w), round(y*h)) for x, y in zip(coords[::2], coords[1::2])]
        if all(0 <= x < w and 0 <= y < h for x, y in points):
            draw.line(points + points[:1], fill="#ffc107", width=max(2, round(min(w,h)/200)))
            draw.text(points[0], f"polygon {c}: {CLASS_NAMES[c]}", fill="#ffc107", font=font,
                      stroke_width=1, stroke_fill="black")
    return image


def main():
    prior_manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))["groups"]
    existing = {entry["image_id"]: entry for entry in prior_manifest}
    if len(existing) != 711:
        raise RuntimeError("Existing review package is not the expected 711-group package")
    with zipfile.ZipFile(APP) as app, zipfile.ZipFile(SCHOOL) as school:
        app_members = members(app, "app")
        school_members = members(school, "school")
        groups = cluster_source_ids(app, app_members)
        group_ids = {"G" + hashlib.sha256("|".join(sids).encode()).hexdigest()[:12] for sids in groups}
        if not set(existing).issubset(group_ids):
            raise RuntimeError("Existing group IDs differ; preserve package and investigate")
        recovered = []
        dest = ROOT / "recoverability"
        (dest / "annotated").mkdir(parents=True, exist_ok=True)
        (dest / "contact_sheets").mkdir(parents=True, exist_ok=True)
        for sids in sorted(groups, key=lambda x: x[0]):
            gid = "G" + hashlib.sha256("|".join(sids).encode()).hexdigest()[:12]
            if gid in existing:
                continue
            copies = [m for sid in sids for m in app_members[sid] + school_members.get(sid, [])]
            states = [(m, *label_state(app if m["origin"] == "app" else school, m)) for m in copies]
            if any(state not in ("empty", "polygon-only") for _, state, _, _ in states):
                raise RuntimeError(f"Unexpected excluded group state: {gid}")
            polygon_classes = sorted({c for _, _, polys, _ in states for c, _ in polys})
            kind = "polygon-only" if polygon_classes else "empty-only"
            options = [(decoded(app if m["origin"] == "app" else school, m), m, polys)
                       for m, _, polys, _ in states]
            options.sort(key=lambda x: (bool(x[2]), x[0].shape[0]*x[0].shape[1], x[1]["name"]))
            frame, rep, polys = options[-1]
            rendered = render_recoverability(frame, polys)
            path = dest / "annotated" / f"{gid}.jpg"
            rendered.save(path, quality=92)
            recovered.append({"image_id": gid, "source_ids": sids,
                              "source_copies": [{"origin": m["origin"], "name": m["name"],
                                                 "label": m["label"], "split": m["split"],
                                                 "label_state": state,
                                                 "original_label_rows": len(rows)}
                                                for m, state, _, rows in states],
                              "representative": {"origin": rep["origin"], "name": rep["name"]},
                              "kind": kind, "polygon_class_hints": polygon_classes,
                              "image_path": f"recoverability/annotated/{gid}.jpg",
                              "contact_sheet": "", "attribution": "Roboflow app v1; School v1 if present",
                              "license_declared": "CC BY 4.0 in export README; upstream rights unverified"})
        if len(recovered) != 244:
            raise RuntimeError(f"Expected 244 recoverability groups, found {len(recovered)}")
        # One contact-sheet tile per group. Polygon class hints remain unverified.
        buckets = defaultdict(list)
        for entry in recovered:
            classes = entry["polygon_class_hints"]
            bucket = (f"polygon_{classes[0]}_{CLASS_NAMES[classes[0]].lower().replace(' ', '_')}"
                      if len(classes) == 1 else "polygon_multiple_classes" if classes else "empty_unlabelled")
            buckets[bucket].append(entry)
        font = ImageFont.load_default()
        for bucket, entries in buckets.items():
            folder = dest / "contact_sheets" / bucket
            folder.mkdir(parents=True, exist_ok=True)
            for start in range(0, len(entries), 24):
                batch = entries[start:start+24]
                sheet = Image.new("RGB", (1360, 310*math.ceil(len(batch)/4)), "white")
                draw = ImageDraw.Draw(sheet)
                name = f"sheet_{start//24+1:03d}.jpg"
                for i, entry in enumerate(batch):
                    x, y = (i % 4)*340, (i // 4)*310
                    im = Image.open(ROOT / entry["image_path"])
                    im.thumbnail((328, 255))
                    sheet.paste(im, (x+(340-im.width)//2, y+5))
                    draw.text((x+6, y+263), entry["image_id"], fill="black", font=font)
                    draw.text((x+6, y+280), entry["kind"] + " (not approved)", fill="#a65e00", font=font)
                    entry["contact_sheet"] = f"recoverability/contact_sheets/{bucket}/{name}"
                sheet.save(folder / name, quality=88)
        (ROOT / "recoverability_manifest.json").write_text(json.dumps(recovered, indent=2), encoding="utf-8")

    old = {}
    decisions_path = ROOT / "queue_reviews.csv"
    if decisions_path.exists():
        with decisions_path.open(encoding="utf-8-sig", newline="") as f:
            old = {(r["queue"], r["image_id"], r["class_id"]): r for r in csv.DictReader(f)}
    legacy = {}
    with (ROOT / "review_sheet.csv").open(encoding="utf-8-sig", newline="") as f:
        legacy = {(r["image_id"], r["disease_class_id"]): r for r in csv.DictReader(f)}
    rows = []
    for entry in prior_manifest:
        queue = "main" if entry["selection_tier"] == "strict-format" else "mixed-format"
        for c in entry["classes"]:
            prev = legacy[(entry["image_id"], str(c))]
            row = {"queue": queue, "image_id": entry["image_id"], "class_id": str(c),
                   "disease_class": CLASS_NAMES[c], "source_ids": ";".join(entry["source_ids"]),
                   "source": entry["representative"]["origin"],
                   "annotation_count": prev["annotation_count"],
                   "issue_description": prev["issue_description"],
                   "image_path": prev["annotated_image"], "contact_sheet": prev["contact_sheets"],
                   "attribution": prev["attribution"], "license_declared": prev["license_declared"],
                   "review_status": prev["review_status"], "reviewer_decision": prev["reviewer_decision"],
                   "reviewer": "", "reviewer_notes": prev["correction_notes"],
                   "correction_requirements": "", "reviewed_at": ""}
            rows.append(row)
    for entry in recovered:
        classes = entry["polygon_class_hints"]
        class_id = ";".join(str(c) for c in classes) if classes else "unlabelled"
        row = {"queue": "recoverability", "image_id": entry["image_id"], "class_id": class_id,
               "disease_class": "; ".join(CLASS_NAMES[c] for c in classes) if classes else "Unlabelled / empty",
               "source_ids": ";".join(entry["source_ids"]),
               "source": entry["representative"]["origin"], "annotation_count": "0",
               "issue_description": entry["kind"] + "; not a clean detection label",
               "image_path": entry["image_path"], "contact_sheet": entry["contact_sheet"],
               "attribution": entry["attribution"], "license_declared": entry["license_declared"],
               "review_status": "Unreviewed", "reviewer_decision": "", "reviewer": "",
               "reviewer_notes": "", "correction_requirements": "", "reviewed_at": ""}
        rows.append(row)
    for row in rows:
        key = (row["queue"], row["image_id"], row["class_id"])
        if key in old:
            for field in DECISION_FIELDS:
                row[field] = old[key].get(field, row[field])
    if len(rows) != 1035 or len({r["image_id"] for r in rows}) != 955:
        raise RuntimeError("Queue row/group counts differ from expected baseline")
    with decisions_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader(); writer.writerows(rows)
    counts = {q: len({r["image_id"] for r in rows if r["queue"] == q})
              for q in ("main", "mixed-format", "recoverability")}
    summary = {"queue_group_counts": counts, "review_rows": len(rows),
               "unique_groups": len({r["image_id"] for r in rows}),
               "recoverability_kind_counts": dict(Counter(e["kind"] for e in recovered)),
               "recoverability_contact_sheets": sum(math.ceil(len(v)/24) for v in buckets.values()),
               "automatic_approvals": 0}
    (ROOT / "queue_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
