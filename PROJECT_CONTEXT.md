# CEPA project context

CEPA ("From Field to Fair Grade") is an Android onion-quality inspection app.
The implemented workflow is harvested **bulb** inspection, not plant-disease
field diagnosis. Flutter authenticates to FastAPI, creates a batch, uploads an
image, creates an asynchronous ML job, polls it, and displays the stored real
OnionAI result. A separate RTX laptop worker polls jobs, downloads images,
runs the existing OnionAI bulb pipeline, and submits the complete result.
History, PDF reports, AI suggestion reports, and a Firebase Realtime Database
gas-sensor view are also present. The suggestion endpoint has a deterministic
fallback; no hosted LLM provider is proven configured.

## Source layout

- `Backend/`: FastAPI (`main.py`), JWT (`auth.py`), SQLAlchemy/psycopg
  (`database.py`), jobs/results/history/suggestions, SQL migrations, tests.
- `Frontend/cepa/`: Flutter Android app, assets, tests, Firebase client setup.
- `onionAI project/`: bulb pipeline, worker, local API, training scripts,
  checkpoints, datasets, reports, and separate `plant_disease/` research.
- `migration/`: new-laptop instructions and local inventory/transfer evidence.

The folder name `onionAI project` was retained: existing code and documentation
refer to it. There is no `hardware/` source tree or ESP8266 `.ino` file in the
inspected workspace; obtain firmware separately from its owner if needed.

## Bulb ML and data semantics

`onion_worker.py` currently passes `reference_confirmed=True` to
`analyze_image`; this is a capture-flow assumption, not proof of a visible
reference. The pipeline still determines whether physical calibration is
available. `onion_pipeline.py` uses the segmentation checkpoint for onion/reference
regions and a separate four-class YOLO defect checkpoint (`double_split`,
`onion`, `rotten`, `sprout`). `size_measurement.py`, `quality_engine.py`, and
`batch_grading.py` implement measurement/grading. Physical measurement
requires a genuinely detected 50×50 mm reference; without it the pipeline can
complete with defects but without verified size/grade. Flutter also contains a
configurable demonstration size override; never confuse displayed demo values
with physical measurements. See source and tests before changing either path.

## Persistence and deployment intent

FastAPI uses a PostgreSQL `DATABASE_URL`, JWT secret, worker bearer token, and
`CEPA_IMAGE_STORAGE=database` for temporary Render Free hosting. Images are
stored in `batch_images BYTEA`; this is demo-scale only. Neon PostgreSQL Free
is the selected fresh database; Render Free is the planned web host. The old
Hostinger database is not being recovered. No Neon smoke pass or Render deploy
was verified at the time of this handoff. See `Backend/NEON_RENDER_SETUP.md`.

Flutter's backend URL is supplied at build time through `CEPA_BACKEND_URL`.
The laptop worker needs `ONIONAI_BACKEND_URL`, `ONIONAI_WORKER_TOKEN`, and an
optional stable `ONIONAI_WORKER_ID`. Firebase gas sensing remains independent
of FastAPI and requires the original Firebase project configuration and data
permissions. Never place backend or worker secrets in an APK.

## Plant-disease research

`onionAI project/plant_disease/` contains local source datasets, COLD
classification data, curation artifacts, and an EfficientNet-B0 binary research
baseline. The four priority disease classes are not expert-confirmed; the
provisional detection set is not training-ready. The research model is **not**
integrated into Flutter, backend jobs, or the bulb model. Read
`plant_disease/curation/autonomous/FINAL_DATASET_REPORT.md` and
`plant_disease/AUTONOMOUS_PROGRESS.md` before further claims.

## Historical decisions and constraints

The original Hostinger VPS expired. Moving to Neon/Render requires fresh empty
schema migration, private environment secrets, and live hosted round-trip
tests. Local unit tests do not prove the hosted worker or phone flow. Dataset
archives and checkpoints remain on the old laptop unless transferred
separately; the Git repository is not a full binary-data backup.
