"""Inventory CEPA locally without reading file contents or altering sources."""

import csv
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).with_name("LOCAL_INVENTORY.csv")
DATA_SEGMENTS = {
    "data", "sih dataset", "sih_balanced", "sih_balanced_v2",
    "cepa_defect_v2", "onion detection.v1i.yolov8",
    "onion segmentation.v7-full.yolov11", "real_images",
}
GENERATED_SEGMENTS = {
    ".venv", ".dart_tool", "build", "__pycache__", ".idea", "tmp",
    ".gradle", ".kotlin", "v2_predictions", "reports", "backups",
}
SECRET_NAMES = {".env", "google-services.json", "key.properties", "service-account.json"}


def classify(rel: Path) -> tuple[str, str, str, str]:
    parts = {part.lower() for part in rel.parts}
    name = rel.name.lower()
    suffix = rel.suffix.lower()
    sensitive = (
        name in SECRET_NAMES
        or name.endswith((".jks", ".keystore", ".p12", ".pem", ".key"))
        or (name.startswith(".env") and name != ".env.example")
        or "real_images" in parts
    )
    if sensitive:
        return "credential or personal data", "local private transfer", "no", "yes"
    if parts & GENERATED_SEGMENTS or name.endswith((".pyc", ".apk", ".cache")):
        return "generated build, cache, report, or local output", "regenerate locally", "no", "possible"
    if suffix in {".pt", ".pth", ".ckpt"}:
        return "model checkpoint", "separate verified transfer or approved Git LFS", "yes", "no"
    if parts & DATA_SEGMENTS or suffix in {".zip", ".tar", ".gz", ".parquet"}:
        return "dataset/archive or source data", "separate rights-aware transfer", "yes", "possible"
    if rel.parts[0].lower() == "backend":
        purpose = "FastAPI source, test, migration, or configuration"
    elif rel.parts[0].lower() == "frontend":
        purpose = "Flutter/Android source, asset, test, or reference"
    elif rel.parts[0].lower().startswith("onionai"):
        purpose = "OnionAI source, curation script, manifest, or documentation"
    else:
        purpose = "project documentation or migration tooling"
    return purpose, "Git candidate after audit", "yes", "no"


def main() -> None:
    rows = []
    for directory, _, files in os.walk(ROOT):
        for filename in files:
            path = Path(directory, filename)
            if path == OUT or ".git" in path.parts:
                continue
            rel = path.relative_to(ROOT)
            if rel.parts[:2] == ("migration", "private"):
                continue  # Generated transfer bundle; its own hash is in the handoff.
            purpose, handling, required, sensitive = classify(rel)
            try:
                size = path.stat().st_size
            except OSError:
                size = -1
            rows.append((rel.as_posix(), size, purpose, required, handling, sensitive))
    rows.sort(key=lambda row: row[0].lower())
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("relative_path", "size_bytes", "purpose", "required_for_development", "handling", "sensitive"))
        writer.writerows(rows)
    print(f"Inventory written: {len(rows)} files, {OUT}")


if __name__ == "__main__":
    main()
