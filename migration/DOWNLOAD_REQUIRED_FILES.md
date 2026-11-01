# Downloads and private transfers for a new Windows laptop

Versions below are the **observed old-laptop environment**, not a promise that
the same packages are still offered online. Use official installers and verify
compatibility on the new GPU/driver before choosing a PyTorch wheel. Unknown
download sizes and licenses are intentionally left unknown.

## Required software

| Item | Observed version / source | Purpose and destination | Verification |
| --- | --- | --- | --- |
| Git for Windows | 2.55.0; [official](https://git-scm.com/download/win) | Clone repository | `git --version` |
| Git LFS | 3.7.1 locally; [official](https://git-lfs.com/) | Only if approved model LFS transfer is used | `git lfs version` |
| Python backend | 3.14.7; [official](https://www.python.org/downloads/windows/) | `Backend/.venv` | `python --version` |
| Python OnionAI | 3.13.15; [official](https://www.python.org/downloads/windows/) | `onionAI project/.venv` | `python --version` |
| Flutter SDK | 3.47.3 / Dart 3.13.3 locally; [official](https://docs.flutter.dev/install) | Add SDK `bin` to PATH | `flutter --version` |
| Android Studio/SDK | Platform 36, build tools 36.0.0 locally; [official](https://developer.android.com/studio) | Android SDK and emulator/ADB | `flutter doctor -v` |
| JDK | Temurin 17.0.20.1 locally; [official](https://adoptium.net/temurin/releases/) | Gradle Android build | `java -version` |
| NVIDIA driver | 581.86 locally; [official](https://www.nvidia.com/en-us/drivers/) | GPU inference, if new laptop has NVIDIA GPU | `nvidia-smi` |
| PostgreSQL client tools | Not installed locally; [official](https://www.postgresql.org/download/windows/) | Optional direct Neon schema administration | `psql --version` |

VS Code and Codex are optional editors: [VS Code](https://code.visualstudio.com/Download),
[Codex](https://openai.com/codex/). Firebase CLI and FlutterFire CLI are needed
only to reconfigure the authorized Firebase project:
[Firebase CLI](https://firebase.google.com/docs/cli),
[FlutterFire setup](https://firebase.google.com/docs/flutter/setup).

## Packages and model assets

Backend packages come from `Backend/requirements.txt` and dev packages from
`requirements-dev.txt`. Flutter dependencies are resolved from
`Frontend/cepa/pubspec.lock`. OnionAI's observed demo packages are pinned in
`onionAI project/requirements-demo.txt` (Ultralytics 8.4.144, NumPy 2.5.2,
OpenCV 5.0.0.93, Torch 2.14.0, TorchVision 0.29.0). Choose the compatible
Windows/CUDA PyTorch installation from the [official selector](https://pytorch.org/get-started/locally/);
the local `+cu130` build is not presumed downloadable on a different machine.

The two **required bulb checkpoints** and optional research checkpoints have
no verified public download URL. Transfer the exact local files privately and
verify hashes in `MODEL_AND_ARCHIVE_HASHES.md`. Do not substitute generic
pretrained YOLO weights for trained CEPA checkpoints.

## Datasets, Firebase, and optional research

The original bulb and plant-disease ZIPs are local files listed with hashes
in `MODEL_AND_ARCHIVE_HASHES.md`; public acquisition links and upstream rights
for all of them are **not verified**. Preserve through private local transfer
subject to owner/rights review, not a public download claim. COLD's source is
[Project-AgML/COLD](https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification),
with source/licensing caveats in
`onionAI project/plant_disease/curation/external/SOURCE_LICENSE_REGISTER.md`.
No plant-disease data or research checkpoint is needed for the bulb app.

The authorized Firebase owner must restore `google-services.json` privately
or regenerate it using FlutterFire. ESP8266 firmware and its credentials were
not found in this workspace; request them separately. All unknown external
asset sizes and exact reacquisition checksums must be verified before use.
