"""Create a local, unencrypted transfer ZIP without changing original files.

This is NOT for GitHub upload. Move it only via an approved encrypted medium.
"""

import hashlib
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).with_name("private") / "CEPA_PRIVATE_ASSETS.zip"
SKIP_DIRS = {".venv", "__pycache__", ".git", "build", ".dart_tool", ".gradle"}
SKIP_NAMES = {".env", "key.properties"}
SKIP_SUFFIXES = {".pem", ".p12", ".jks", ".keystore", ".key"}


def assets():
    roots = [ROOT / "onionAI project", ROOT / "Frontend" / "UI_Ref_Images", ROOT / "Frontend" / "Document"]
    for source_root in roots:
        if not source_root.exists():
            continue
        for directory, dirs, files in os.walk(source_root):
            dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
            for name in files:
                path = Path(directory, name)
                if name in SKIP_NAMES or name.startswith(".env") or path.suffix.lower() in SKIP_SUFFIXES:
                    continue
                yield path
    for path in (
        ROOT / "Frontend" / "cepa" / "android" / "app" / "google-services.json",
        ROOT / "Frontend" / "cepa" / "test_image.jpg",
    ):
        if path.is_file():
            yield path


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for path in assets():
            archive.write(path, arcname=path.relative_to(ROOT).as_posix())
            count += 1
    with zipfile.ZipFile(OUTPUT) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError("Transfer ZIP integrity check failed")
    digest = hashlib.sha256()
    with OUTPUT.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    print(f"Private local transfer bundle: {count} files, {OUTPUT.stat().st_size} bytes")
    print(f"SHA-256: {digest.hexdigest().upper()}")
    print("Unencrypted: use an approved encrypted drive; NEVER upload this ZIP to GitHub")


if __name__ == "__main__":
    main()
