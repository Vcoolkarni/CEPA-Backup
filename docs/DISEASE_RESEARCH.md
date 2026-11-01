# Plant-disease research boundary

The separate `onionAI project/plant_disease/` work is **not** a production
field-disease detector. Its COLD-derived EfficientNet-B0 baseline predicts a
research binary source label on close leaf images; it does not identify four
priority diseases or locate multiple diseased plants. The provisional YOLO
symptom-region staging set is not expert-approved for training.

Primary source documents: `CLASSIFICATION_FEASIBILITY_REPORT.md`,
`CLASS_MAPPING_JUSTIFICATION.md`, `CLASSIFICATION_DATASET_PLAN.md`,
`AUTONOMOUS_PROGRESS.md`, and
`curation/autonomous/FINAL_DATASET_REPORT.md`. The latter records **0
expert-confirmed usable unique originals**, not zero potentially useful
images. Keep quarantined Healthy/Rust/Xanthomonas and ambiguous labels
separate. Do not silently map classes, train, or integrate into Flutter.
