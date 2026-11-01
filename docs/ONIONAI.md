# OnionAI bulb inference and worker

`onionAI project/onion_pipeline.py` is the bulb inference entry point;
`config.py` names the active segmentation and four-class defect checkpoints.
`size_measurement.py`, `quality_engine.py`, `batch_grading.py`, and
`reporting.py` are the existing measurement, grade and report logic. The
worker in `onion_worker.py` is the active long-lived backend client.
`local_api.py` is a separate local diagnostic API, not the deployed worker.
The Backend folder contains an older worker copy that is not the active
Render service.

The worker polls the backend, downloads assigned bytes to a temporary file,
calls the existing pipeline with `reference_confirmed=True`, submits the
complete JSON and cleans up. The pipeline still decides whether a reference
can calibrate physical size. This caller flag is not an independently
verified physical-reference observation. Do not change model thresholds,
weights, association or grade rules as part of migration.

Required trained bulb checkpoint paths and hashes are in
`migration/MODEL_AND_ARCHIVE_HASHES.md`. Generic YOLO download weights in
the directory do not replace CEPA-trained checkpoints. Test with
`python -m unittest -v test_pipeline.py test_onion_worker.py` from the OnionAI
folder after restoring dependencies and weights.
