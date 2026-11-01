"""Verify the pinned COLD raw shard against CEPA source-image representatives.

Preserves source archives and image bytes. Outputs are derived acquisition records,
not expert disease confirmation or object-detection annotations.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq
from PIL import Image, ImageOps


PLANT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = PLANT / "data" / "external" / "cold_agml_raw"
SHARD = SOURCE / "train-00000-of-00001.parquet"
LOCAL_MANIFEST = PLANT / "curation" / "autonomous" / "FINAL_DATASET_MANIFEST.csv"
LOCAL_ZIPS = {
    "app": PLANT / "data" / "source" / "app_onion_disease.zip",
    "school": PLANT / "data" / "source" / "school_onion_disease.zip",
}
LABELS = {
    0: "Iris yellow virus",
    1: "Stemphylium leaf blight and Colletotrichum leaf blight",
    2: "healthy",
    3: "purple blotch",
}
FIELDS = ["source", "source_revision", "row_index", "original_path", "extracted_path",
          "original_label_id", "original_label", "annotation_type", "width", "height",
          "image_format", "sha256", "pixel_sha256", "phash64", "local_exact_match",
          "local_near_match", "cold_exact_match", "cold_near_match", "duplicate_status",
          "priority_class_candidate", "detection_ready", "rights_status"]


def signature(data: bytes):
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    rgb = np.asarray(image)
    small = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (32, 32), interpolation=cv2.INTER_AREA)
    dct = cv2.dct(np.float32(small))[:8, :8]
    median = np.median(dct[1:])
    bits = (dct > median).flatten()
    phash = sum(int(bit) << i for i, bit in enumerate(bits))
    compare = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (64, 64), interpolation=cv2.INTER_AREA)
    return {
        "width": image.width,
        "height": image.height,
        "format": Image.open(io.BytesIO(data)).format,
        "sha": hashlib.sha256(data).hexdigest(),
        "pixel": hashlib.sha256(image.tobytes()).hexdigest(),
        "phash": phash,
        "compare": compare,
    }


def is_near(left, right):
    if (left["phash"] ^ right["phash"]).bit_count() > 5:
        return False
    if abs(left["width"] / left["height"] - right["width"] / right["height"]) > 0.08:
        return False
    a = left["compare"].astype(np.float32)
    b = right["compare"].astype(np.float32)
    # Similarity check suppresses pHash collisions. This deliberately misses crops/rotations.
    mse = float(np.mean((a - b) ** 2))
    return mse <= 400.0


def main():
    HERE.mkdir(parents=True, exist_ok=True)
    images_dir = SOURCE / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    with LOCAL_MANIFEST.open(encoding="utf-8-sig", newline="") as handle:
        local_rows = list(csv.DictReader(handle))
    local = []
    with zipfile.ZipFile(LOCAL_ZIPS["app"]) as app, zipfile.ZipFile(LOCAL_ZIPS["school"]) as school:
        archives = {"app": app, "school": school}
        for row in local_rows:
            try:
                sig = signature(archives[row["source_origin"]].read(row["source_member"]))
                sig["id"] = row["image_id"]
                local.append(sig)
            except (KeyError, OSError, ValueError) as error:
                raise RuntimeError(f"Cannot read local source {row['image_id']}: {error}") from error

    table = pq.read_table(SHARD, columns=["image", "label"])
    rows = []
    cold = []
    for index, record in enumerate(table.to_pylist()):
        data = record["image"]["bytes"]
        original_path = record["image"]["path"] or ""
        label_id = int(record["label"])
        sig = signature(data)
        extension = ".jpg" if sig["format"] == "JPEG" else ".png" if sig["format"] == "PNG" else ".bin"
        output = images_dir / f"raw_{index:04d}_{sig['sha'][:12]}{extension}"
        if output.exists():
            if hashlib.sha256(output.read_bytes()).hexdigest() != sig["sha"]:
                raise RuntimeError(f"Existing extracted image differs: {output}")
        else:
            output.write_bytes(data)
        local_exact = [x["id"] for x in local if x["sha"] == sig["sha"] or x["pixel"] == sig["pixel"]]
        local_near = [x["id"] for x in local if x["id"] not in local_exact and is_near(sig, x)]
        cold_exact = [x["id"] for x in cold if x["sha"] == sig["sha"] or x["pixel"] == sig["pixel"]]
        cold_near = [x["id"] for x in cold if x["id"] not in cold_exact and is_near(sig, x)]
        sig["id"] = f"cold_{index:04d}"
        cold.append(sig)
        status = "exact" if local_exact or cold_exact else "near" if local_near or cold_near else "unmatched"
        rows.append({
            "source": "COLD/AgML raw", "source_revision": "72774f4bbb98b550d9f3be8c0d0e1e3d4e435fba",
            "row_index": index, "original_path": original_path,
            "extracted_path": str(output.relative_to(PLANT)).replace("\\", "/"),
            "original_label_id": label_id, "original_label": LABELS[label_id],
            "annotation_type": "image-level classification", "width": sig["width"], "height": sig["height"],
            "image_format": sig["format"], "sha256": sig["sha"], "pixel_sha256": sig["pixel"],
            "phash64": f"{sig['phash']:016x}", "local_exact_match": ";".join(local_exact),
            "local_near_match": ";".join(local_near), "cold_exact_match": ";".join(cold_exact),
            "cold_near_match": ";".join(cold_near), "duplicate_status": status,
            "priority_class_candidate": "Purple Blotch" if label_id == 3 else "",
            "detection_ready": "false", "rights_status": "declared CC BY 4.0; upstream from Mendeley; verify original-photo rights",
        })
    out = HERE / "ACQUISITION_MANIFEST.csv"
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "local_representatives": len(local), "cold_raw_rows": len(rows),
        "cold_class_rows": dict(Counter(row["original_label"] for row in rows)),
        "cold_exact_duplicates": sum(row["duplicate_status"] == "exact" for row in rows),
        "cold_near_duplicates": sum(row["duplicate_status"] == "near" for row in rows),
        "cold_unmatched": sum(row["duplicate_status"] == "unmatched" for row in rows),
        "cold_priority_purple_unmatched": sum(row["original_label_id"] == 3 and row["duplicate_status"] == "unmatched" for row in rows),
        "cold_local_exact": sum(bool(row["local_exact_match"]) for row in rows),
        "cold_local_near": sum(bool(row["local_near_match"]) for row in rows),
        "shard_sha256": hashlib.sha256(SHARD.read_bytes()).hexdigest(),
    }
    (HERE / "verification_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
