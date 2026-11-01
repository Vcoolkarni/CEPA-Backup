"""Prepare exact source-image copies for the focused, non-destructive review UI."""

from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUTOMATED = HERE.parent
SOURCE = HERE.parents[2] / "data" / "source"
ZIPS = {"app": SOURCE / "app_onion_disease.zip",
        "school": SOURCE / "school_onion_disease.zip"}


def prepare():
    with (AUTOMATED / "focused_human_queue.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    findings = {g["image_id"]: g for g in json.loads(
        (AUTOMATED / "group_findings.json").read_text(encoding="utf-8"))["groups"]}
    ids = sorted({r["image_id"] for r in rows})
    if len(ids) != 156 or len(rows) != 182 or len({(r["queue"], r["image_id"], r["class_id"]) for r in rows}) != 182:
        raise ValueError("Focused queue count/key mismatch; inspect inputs before preparing assets")
    target = HERE / "original"
    target.mkdir(parents=True, exist_ok=True)
    manifest = []
    with zipfile.ZipFile(ZIPS["app"]) as app, zipfile.ZipFile(ZIPS["school"]) as school:
        archives = {"app": app, "school": school}
        for gid in ids:
            group = findings[gid]
            rep = group["representative"]
            raw = archives[rep["origin"]].read(rep["name"])
            extension = Path(rep["name"]).suffix.lower()
            if extension not in {".jpg", ".jpeg", ".png"}:
                raise ValueError(f"Unsupported source image format: {gid}")
            dest = target / f"{gid}{extension}"
            if dest.exists() and dest.read_bytes() != raw:
                raise ValueError(f"Existing review copy differs from source: {dest}")
            if not dest.exists():
                dest.write_bytes(raw)
            manifest.append({"image_id": gid, "original_path": f"original/{dest.name}",
                             "source_origin": rep["origin"], "source_member": rep["name"],
                             "sha256": hashlib.sha256(raw).hexdigest(),
                             "attribution": group["attribution"],
                             "license_declared": group["license_declared"]})
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {len(manifest)} exact source-image copies and {len(rows)} review rows")


if __name__ == "__main__":
    prepare()
