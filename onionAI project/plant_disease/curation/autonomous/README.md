# CEPA autonomous curation outputs

This directory is **derived work only**. It does not change `data/source/*.zip`, original labels, `review/queue_reviews.csv`, `automated/pilot_review/pilot_reviews.csv`, trained models, Flutter, or the backend.

From `C:\Cepa\onionAI project`, reproduce the current outputs with:

```powershell
.\.venv\Scripts\python.exe plant_disease\curation\autonomous\prepare_dataset.py
.\.venv\Scripts\python.exe plant_disease\curation\autonomous\validate_dataset.py
.\.venv\Scripts\python.exe -m unittest -v plant_disease\curation\autonomous\test_autonomous.py plant_disease\curation\automated\test_quality_screen.py plant_disease\curation\automated\pilot_review\test_pilot_review.py plant_disease\curation\automated\batch_review\test_batch_review.py
```

`prepare_dataset.py` verifies original ZIP hashes before writing. On rerun it refuses to overwrite an existing derived image or label whose bytes differ. `validate_dataset.py` checks all provisional pairs and reports exact and SIFT-verified cross-split duplicate evidence. It always leaves `training_ready=false` until an independently approved promotion workflow exists.

Outputs:

- `CURATION_DECISIONS.csv`: one **automated** decision per existing image/class row. `KEEP` means structural candidate only; `CORRECT` may mean manual geometry/coverage work remains. Neither is expert disease approval.
- `pilot_automated_assessment.csv`: 24 pilot rows with visual geometry/quality notes and confidence limited to those observations.
- `FINAL_DATASET_MANIFEST.csv`: all 955 visual groups, provenance, flags, split or quarantine location.
- `derived_corrections/labels/`: only tiny, deterministic normalized-edge clips. No source label is overwritten; no overlapping box is deleted.
- `provisional_yolo/`: 188 structurally staged image/label pairs in a four-class group-aware split. It is **not an approved training set**.
- `quarantine/`: 767 exact source-byte image copies, original representative labels and a separate manifest. The 188 staged groups remain held from training too.
- `DATASET.yaml`: format/schema staging aid, explicitly marked provisional. **Do not train from it yet.**
- `VALIDATION_RESULTS.json`, `FINAL_DATASET_REPORT.md`, `QUARANTINE_REPORT.md`, `PUBLIC_SOURCE_CANDIDATES.md`: validation, limitations, and source research.

Do not promote an image merely because this automation says `KEEP` or a source licence declares CC BY 4.0. Class identity, complete symptom-region annotations, upstream photograph rights, and independent capture provenance still require verification. No external images have been acquired or counted.
