# CEPA migration handoff — publication pending

**Do not rely on GitHub as the sole backup yet.** The connected GitHub account
is `Vcoolkarni`, but `Vcoolkarni/CEPA` returned 404 and was absent from its
accessible repository list. No private repository URL, remote push, branch
on GitHub, or uploaded LFS object can be claimed. The local repository is on
branch `main`; its initial commit is
`2d55d4714c46d5e6dcb2fb6abfa8a1806545ed5a`. There is **no remote**.
The verified handoff state is tagged `cepa-migration-handoff-2026-11-01`; use
`git rev-parse HEAD` after cloning for the exact local tip. Do not make a
repository public.

## Source tree

The original layout was preserved: `Backend/`, `Frontend/cepa/`, and
`onionAI project/`. Root handoff files are `AGENTS.md`, `PROJECT_CONTEXT.md`,
`PROJECT_STATUS.md`, and `ARCHITECTURE.md`; technical guides are under
`docs/`; installation/verification/asset hashes are under `migration/`.
No `onionAI/` move was attempted because it would change active paths. No
hardware firmware exists in the inspected project.

## Included versus separate

The local Git commit includes Backend/Flutter/OnionAI source and tests,
Flutter app assets and licenses, SQL migrations, placeholder environment
examples, plant-research code, curation scripts/metadata (not images), and
these docs. It
excludes virtual environments, builds/APKs, caches, generated reports,
personal scans, private Firebase Android config, original/extracted datasets,
curation review media, all checkpoints, and local inventory. This is a
**source** handoff, not a complete binary-data backup.

See `migration/INVENTORY_SUMMARY.md`, `LOCAL_INVENTORY.csv` (private local),
`ASSET_HASHES.csv`, and `MODEL_AND_ARCHIVE_HASHES.md`. Model/dataset asset
rights are not fully cleared for GitHub redistribution. Transfer them via an
authorized private medium and verify SHA-256 on the new laptop. Keep the
plant-disease source attribution and licensing records alongside data. Never
present provisional curation as expert-approved. The exact contents of a
future private transfer archive must be reviewed for credentials/personal
photos before sharing.

A local **unencrypted** archive was created and ZIP-integrity checked:
`migration/private/CEPA_PRIVATE_ASSETS.zip` (32,747 files; 2,166,692,402
bytes; SHA-256
`261972A31844BA0D171A66DF8EFFA154E001996FCFD02FCEDCD9CC28A54B7541`).
It contains the OnionAI tree excluding virtual environments/caches, plus UI
references/reports and the Firebase Android client config. It can contain
personal test imagery and unclear-rights data. **Never upload it to GitHub or
send it unencrypted**; copy only via an approved encrypted drive and verify
its hash before extraction. The archive is ignored by Git. It does not include
backend secrets, signing keys, or the old backend snapshot archive.

## Setup and first tasks

Follow `migration/NEW_LAPTOP_SETUP.md`, then
`migration/VERIFICATION_CHECKLIST.md`. Restore/checkpoint hashes before
starting OnionAI. Obtain authorized Firebase Android configuration and
ESP8266 firmware separately. The first new Codex task should verify the
clone, separately transferred assets, test suites and actual new laptop CUDA
environment; only then continue the Neon empty-DB smoke and Render deploy
preparation. No new-laptop setup or hosted end-to-end flow is verified here.

## Test evidence and known limits

On the old laptop: Backend 45/45; OnionAI worker/pipeline 34/34;
plant classification 9/9; plant curation 5/5; Flutter analyze clean and
55/55 widget tests. A debug APK built for **emulator-local**
`http://10.0.2.2:8000`, at
`Frontend/cepa/build/app/outputs/flutter-apk/app-debug.apk`, SHA-256
`F00B3E64C26D7A4FAD59DC671FE0E07DC75354121C36BF3BAB4C8ABD9E2FC9AB`.
It is not a phone/Render APK and is excluded from Git. A broad legacy OnionAI
test still references an obsolete absolute checkpoint path. Flutter's Android
toolchain reported some unaccepted licenses and future Kotlin-plugin warning.
No Neon migrations, hosted worker round-trip, Render deployment or real gas
sensor reading were verified.

## Publication gate

Before a push: confirm a **private** `Vcoolkarni/CEPA` repository exists and
is accessible; inspect the staged file list/content and Git visibility; then
push and verify the remote commit/branch. Until that happens, repository URL
and remote commit hash remain **unavailable**. No Git LFS files were committed:
trained-weight redistribution rights were not established. See
`migration/SECURITY_AUDIT.md` for identified exclusions and risk checks.
