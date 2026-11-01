# CEPA working instructions

This repository is the handoff for CEPA's existing bulb-inspection application.
Read `PROJECT_CONTEXT.md`, `PROJECT_STATUS.md`, `ARCHITECTURE.md`, and
`migration/NEW_LAPTOP_SETUP.md` before major work. The original OnionAI folder
is deliberately named `onionAI project/`; do not rename it without a verified
path migration and checkpoint/inference tests.

## Boundaries

- Preserve the trained bulb segmentation and defect checkpoints. Do not retrain,
  adjust thresholds, grading, defect association, or reference calibration
  casually. Their paths are in `onionAI project/config.py`.
- Keep experimental plant-disease research separate from production bulb jobs.
  Its four-class dataset is **not** expert-verified or training-ready.
- Firebase gas paths and behavior, Flutter UI, auth, and persisted batch/job
  contracts require focused tests before changes. Never invent ML results.
- Never commit `.env`, JWT/worker tokens, Neon URLs, service-account files,
  `google-services.json`, signing keys, personal scans, or data of unclear
  redistribution rights. See `migration/SECURITY_AUDIT.md`.
- The old Hostinger endpoint is expired. Do not reintroduce it. No Render or
  Neon live deployment has been verified in this handoff.

## Working directories and tests

Backend: `cd Backend`; `python -m unittest discover -v`.
Flutter: `cd Frontend/cepa`; `flutter analyze`, `flutter test`,
`flutter build apk --debug --dart-define=CEPA_BACKEND_URL=<actual HTTPS URL>`.
OnionAI: `cd "onionAI project"`; `python -m unittest -v test_pipeline.py
test_onion_worker.py`. Use project-specific virtual environments from the setup
guide, not any copied `.venv`.

Backend schema order: `Backend/migrations/000_initial_schema.sql`, then
`001_batch_images.sql`, **only on a fresh empty database**. Smoke test must use
a disposable test database, not the demo/production database.

## Coding and review

Keep changes minimal and component-scoped. Add focused tests. Do not publish,
deploy, run real worker jobs, or change Firebase settings based solely on
local tests. Update `PROJECT_STATUS.md` with verified evidence; distinguish
unit tests from physical-phone or hosted end-to-end validation.
