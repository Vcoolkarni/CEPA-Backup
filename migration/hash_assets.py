"""Hash local model/archive assets for private transfer verification."""

import csv
import hashlib
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).with_name("ASSET_HASHES.csv")
ASSET_SUFFIXES = {".pt", ".pth", ".ckpt", ".zip", ".parquet", ".tar", ".gz"}
SKIP_DIRS = {".venv", ".git", ".dart_tool", "build", "__pycache__", ".gradle"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    rows = []
    for directory, dirs, files in os.walk(ROOT):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
        for name in files:
            path = Path(directory, name)
            if path.suffix.lower() not in ASSET_SUFFIXES:
                continue
            relative = path.relative_to(ROOT).as_posix()
            rows.append((relative, path.stat().st_size, sha256(path)))
    rows.sort(key=lambda row: row[0].lower())
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("relative_path", "size_bytes", "sha256"))
        writer.writerows(rows)
    print(f"Hashed {len(rows)} local model/archive assets")


if __name__ == "__main__":
    main()
