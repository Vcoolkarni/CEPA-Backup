# CEPA plant disease autonomous progress

Started 1 November 2026. This log distinguishes completed local work from blocked or unverified stages. No original dataset, bulb model, Flutter app or backend file has been changed.

| Phase | Status | Evidence / next gate |
| --- | --- | --- |
| 1. Dataset acquisition | Paused at rights/access gate | Existing app/School ZIPs and COLD raw shard located; no new dataset met verified-label, provenance, license and authorized-download gates. |
| 2. Classification dataset | Research subset complete; production set blocked | COLD raw 815 rows, 812 duplicate groups; binary-only source-label split 568/122/122. Four-class approved set remains insufficient. |
| 3. Model | Research baseline complete | EfficientNet-B0 binary source-label experiment on RTX 4050; best epoch 9. Not a four-disease/field model. |
| 4. Evaluation | Internal only | 122-row COLD held-out test accuracy 0.8934, macro-F1 0.8922; no independent field/site split or external calibration. |
| 5. OnionAI inference | Guarded research module complete | Cached separate checkpoint, quality heuristics, abstention and explicit field-scene refusal; bulb pipeline unchanged. |
| 6. Backend | Not integrated | Existing JWT, image/job/result contracts inspected. No deployable plant model to expose safely. |
| 7. Flutter | Not integrated | No field-scene predictor to back a meaningful new camera mode. Existing UI unchanged. |
| 8. AI suggestions | Research only | UC IPM/Cornell/extension guidance sources identified; no unsupported disease prediction is linked to recommendations. |
| 9. End-to-end verification/APK | Existing-app baseline verified only | No valid four-class/multi-plant pipeline to test in app. Existing Flutter/backend/bulb unit tests pass and an unchanged bulb-only debug APK was built. |

## Commands and findings

- Inspected plant_disease tree: original local datasets are ZIP files, not the extracted source directories named in the brief. COLD is under `data/external/cold_agml_raw`.
- `git -C C:\Cepa status --short`: root is not a Git checkout.
- Public OnionNet page advertises 1,485 project images and CC BY 4.0 but gives no upstream provenance. Direct anonymous API export returned 401 in the prior acquisition pass; anonymous dataset-page request returned HTTP 403 in this pass. No authorized anonymous export found yet.
- TOM2024 paper lists onion Fusarium, healthy, Alternaria, virosis and bulb rot, not the exact four CEPA disease classes; not silently mapped.
- COLD raw data hash-validated. Added SIFT/RANSAC-confirmed near-duplicate pair 596/799 beyond the prior two exact pairs: 812 source groups. Group-aware internal split is train 568, validation 122, test 122. No capture-session/site metadata exists.
- `python -B plant_disease\classification\prepare_binary.py` passed; source-label mapping is allowlisted and unknown labels fail closed.
- CUDA PyTorch 2.14.0+cu130 / TorchVision 0.29.0+cu130 on NVIDIA RTX 4050 Laptop (6 GB). Official pretrained EfficientNet-B0 weights downloaded to PyTorch cache. `train_binary.py` completed 10 epochs; details in `classification/RESEARCH_BASELINE_REPORT.md`.
- `calibrate_binary.py` completed validation-only temperature scaling (1.2) and abstention (0.58). This is not field calibration.
- `inference.py` close-leaf research sample returned `uncertain`; field scenes always return `not_assessable`, without named disease or plant localization claims.
- `python -m unittest -v test_pipeline.py test_onion_worker.py`: 34/34 pass, preserving existing bulb processing and worker behavior.
- `python -m unittest discover -s plant_disease\classification -p 'test_*.py' -v`: 9/9 pass. `python -m unittest discover -s plant_disease\curation\autonomous -p 'test_*.py' -v`: 5/5 pass and original ZIP hashes unchanged. `py_compile` passed on all new Python modules/tests.
- New external source review: Zenodo 2026 onion leaf health-status collection has no visible declared license or four-disease labels, so not downloaded. A 545-image Ethiopian field study says data are not public and require author request. Neither unblocks the four-class gate.
- Unchanged Flutter baseline: `flutter analyze` no issues; `flutter test` 54/54 pass; `flutter build apk --debug` succeeds. APK `C:\Cepa\Frontend\cepa\build\app\outputs\flutter-apk\app-debug.apk`, 216,947,043 bytes, SHA-256 `A87CF0F5F548BC66D271B29656DA1F332BF7E8035499BC223002182981C70ECE`. **This APK does not contain a new plant-disease mode.**
- Unchanged backend baseline: `.\.venv\Scripts\python.exe -m unittest discover -s . -p 'test_*.py' -v` passed 30/30. No endpoint added or altered.

## Files changed in this run

- `plant_disease/AUTONOMOUS_PROGRESS.md` (this running log).
- `plant_disease/classification/prepare_binary.py`, `train_binary.py`, `calibrate_binary.py`, `inference.py` and focused tests.
- `plant_disease/classification/derived/binary_manifest.csv`, `binary_summary.json` (derived metadata; source unchanged).
- `plant_disease/classification/runs/cold_binary_research_v1/` (research checkpoints, evaluation and calibration JSON).
- `plant_disease/classification/RESEARCH_BASELINE_REPORT.md`.
- `plant_disease/DISEASE_GUIDANCE_RESEARCH.md` (source-backed content draft only; not deployed).
- `plant_disease/curation/external/UNIQUE_IMAGE_RECONCILIATION.md`, `EXTERNAL_DATASET_RESEARCH.md`, `CLASS_COVERAGE_REPORT.md` (research/count addenda only).

## Blockers

- No current expert-confirmed four-class dataset or site-independent field test set. Training claims and production predictions must not be fabricated.
- COLD's 90-image Stemphylium/Colletotrichum composite cannot be separated; 18 Purple candidates are sparse; Botrytis and Downy remain unsupported. Existing local ZIP disease identities are quarantined, not automatically promoted.
- OnionNet has no verified authorized anonymous export/provenance; other new sources are missing clear rights, compatible class labels, or public data access.
- A close-leaf binary experiment cannot classify multiple plants in field photos. Backend/Flutter plant-mode integration would otherwise fabricate capability, so it is deferred.
- At the end of the preceding plant-disease research run, Flutter and OnionAI worker defaults pointed to the expired Hostinger IP (`http://187.53.138.80`). The subsequent backend-recovery work removed those active defaults; see the recovery addendum below.

## Existing CEPA backend-recovery addendum (1 November 2026)

- Active expired Hostinger defaults removed from Flutter, OnionAI worker, and the unused backend worker copy. Flutter now requires `CEPA_BACKEND_URL` at build time; the laptop worker requires `ONIONAI_BACKEND_URL` at startup.
- Backend source is prepared for Render Free's ephemeral web filesystem by opt-in `CEPA_IMAGE_STORAGE=database`, with migration SQL in `C:\Cepa\Backend\migrations`. This is a temporary demo storage plan, not production durability.
- No Render deployment, PostgreSQL migration, old-data restore, or live phone scan was performed. Details and gates: `C:\Cepa\Backend\RENDER_DEPLOYMENT.md`.

## Neon PostgreSQL smoke-test gate (1 November 2026)

- The selected demo database provider is Neon Free; Render Free remains the future web host. Current setup instructions are in `C:\Cepa\Backend\NEON_RENDER_SETUP.md` (the older Render-Postgres plan is superseded).
- The smoke runner accepts a direct Neon URL via hidden `--prompt` input or `CEPA_TEST_DATABASE_URL`; it optionally accepts a matching pooled URL via hidden input or `CEPA_TEST_POOLED_DATABASE_URL`. Direct is required for the empty-schema guard and ordered migrations; pooled is used for the API smoke when provided. Neither URL is printed.
- Local runner syntax and four focused safety tests pass. A hidden-input run was started but received no connection URL and was cancelled before connecting or changing any database. No Neon migration, pooled API test, or demo-database preparation is claimed.
- Next gate: provide a separate empty disposable Neon test database/branch and enter its direct (and ideally pooled) URL privately in a local terminal. The runner refuses existing objects in `public` and leaves test rows in the disposable database. After it passes, prepare a separate empty demo database for eventual Render deployment; do not run the smoke test against that demo database.
