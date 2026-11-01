# Rebuild CEPA on a new Windows laptop

This is a handoff procedure, **not** a claim that a new laptop has been tested.
Keep the old laptop and a verified private copy of excluded binary assets until
the new installation passes every gate. The source repository alone is not a
complete model/dataset/Firebase backup. Do not connect the worker to a live
backend until its URL and token have been verified privately.

## 0. Obtain source and private assets

Clone the verified **private** CEPA repository once its URL/commit appear in
`MIGRATION_HANDOFF.md`. If the push remains pending, copy the local source tree
by a trusted encrypted drive instead. Preserve the existing
`onionAI project/` name. Copy the excluded checkpoints/archives into their
exact relative paths, compare sizes and SHA-256 against
`MODEL_AND_ARCHIVE_HASHES.md`, and keep dataset rights records. Obtain the
Firebase Android `google-services.json` privately from its authorized owner.
The old laptop has an **unencrypted local**
`migration/private/CEPA_PRIVATE_ASSETS.zip` with the excluded research/model
assets; transfer it only on an encrypted medium, verify its SHA-256 in
`MIGRATION_HANDOFF.md`, then extract under the clone root without overwriting
newer edits. It may contain personal scans and unclear-rights datasets.
Do not import an old `.env`, JWT secret, worker token, signing key, or personal
scan unless intentionally rotated/authorized.

## 1. Workstation prerequisites

The old machine had Windows 11 (25H2), RTX 4050 Laptop GPU with 6 GB VRAM,
NVIDIA driver 581.86, Flutter 3.47.3/Dart 3.13.3, Android SDK platform 36 and
build tools 36.0.0, Temurin JDK 17.0.20.1, backend Python 3.14.7, OnionAI
Python 3.13.15, Git 2.55.0 and Git LFS 3.7.1. A different NVIDIA GPU, CPU,
or compatible driver can work but needs fresh inference validation. Provide
ample free SSD space (the old source trees and generated outputs total several
GiB) and RAM for PyTorch plus Android builds. No exact minimum RAM is proven.

Install from the official links in `DOWNLOAD_REQUIRED_FILES.md`: Git/LFS,
Python 3.14 and 3.13, Flutter, Android Studio/SDK, JDK 17, and (if relevant)
NVIDIA drivers. VS Code/Codex are optional. Add Flutter `bin` to PATH. Set up
Android SDK licenses with `flutter doctor --android-licenses`; the old laptop
still reported some unaccepted licenses despite successful local debug builds.
Check `flutter doctor -v` before building. Do not assume a copied virtual
environment or SDK is portable.

## 2. Backend virtual environment

From PowerShell:

```powershell
cd C:\Cepa\Backend
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -v
```

Keep secrets in process/user environment or an untracked `.env`; copy only
placeholder names from `.env.example`. `DATABASE_URL` is the actual Neon pooled
URL for runtime, with Neon's TLS parameters intact. `JWT_SECRET_KEY` and
`ONIONAI_WORKER_TOKEN` must be new independent secrets. Set
`CEPA_IMAGE_STORAGE=database` on Render Free. For a local backend run, point
to an intentionally selected test database and start:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Do **not** run fresh migrations on a non-empty database. Follow
`Backend/NEON_RENDER_SETUP.md` for direct-versus-pooled URLs, ordered 000/001
migrations, and the disposable smoke test. PostgreSQL `psql` is optional if
the authorized Neon SQL Editor is used; no Postgres server is required on the
laptop when using Neon.

## 3. OnionAI environment and assets

Restore the required model files from `MODEL_AND_ARCHIVE_HASHES.md` first.
Then:

```powershell
cd 'C:\Cepa\onionAI project'
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

Use the [PyTorch Windows/CUDA selector](https://pytorch.org/get-started/locally/)
to install a build compatible with the new GPU/driver/Python. Do not invent a
CUDA wheel URL from the old `+cu130` runtime. Then install/resolve the pinned
packages in `requirements-demo.txt`; if the exact Torch 2.14.0/TorchVision
0.29.0 wheels are unavailable, stop and document a tested compatible pair
before changing dependency pins. Verify:

```powershell
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
.\.venv\Scripts\python.exe -m unittest -v test_pipeline.py test_onion_worker.py
```

The worker needs `ONIONAI_BACKEND_URL=https://<actual-service>.onrender.com`,
`ONIONAI_WORKER_TOKEN` matching the backend, and optional
`ONIONAI_WORKER_ID`. Start it only when authorized to process real jobs:

```powershell
.\.venv\Scripts\python.exe -B onion_worker.py
```

The worker does not host a second server or use `local_api.py`. Do not start
the worker with a guessed URL. Research curation/datasets and the optional
EfficientNet-B0 baseline are not required for bulb inference; transfer them
separately only with their rights records and hashes.

## 4. Flutter Android

```powershell
cd C:\Cepa\Frontend\cepa
flutter pub get
flutter analyze
flutter test
flutter build apk --debug --dart-define=CEPA_BACKEND_URL=https://<actual-service>.onrender.com
```

The APK is `build/app/outputs/flutter-apk/app-debug.apk`. Use an **actual**
HTTPS Render URL for a physical phone; use `http://10.0.2.2:8000` only with an
Android emulator and local backend. The app cannot switch backend without a
rebuild because this is a Dart compile-time define. Restore the authorized
Firebase Android config before the build. If the Firebase project is being
reconfigured, install [Firebase CLI](https://firebase.google.com/docs/cli)
and [FlutterFire CLI](https://firebase.google.com/docs/flutter/setup), sign
in as the project owner, and regenerate client config; never invent a project
ID or database rules. Gas sensor paths are documented in `docs/FIREBASE.md`.

## 5. Full verification and release gate

Run every step in `VERIFICATION_CHECKLIST.md`. Verify original checkpoint
hashes, backend and OnionAI unit tests, Flutter analyzer/tests/APK, then an
approved disposable Neon smoke test. Only after a verified Render deployment
and a reachable laptop worker should a physical-phone scan be used to claim
the end-to-end flow works. Verify history, report generation, auth isolation,
and gas sensor live/offline behavior separately. Do not enable the
experimental plant-disease model in the app.
