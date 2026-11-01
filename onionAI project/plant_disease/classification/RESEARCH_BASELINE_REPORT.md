# COLD binary research baseline — not a CEPA field disease model

Run date: 1 November 2026. This is a local research artifact, **not** an approved four-disease training set or deployment candidate.

## Source and mapping

The pinned COLD/AgML raw shard has 815 image rows and four source labels: 426 `healthy`, 281 `Iris yellow virus`, 90 `Stemphylium leaf blight and Colletotrichum leaf blight`, and 18 `purple blotch`. The composite label was **not** remapped to Stemphylium. All non-healthy labels were pooled only for the experimental question “source-labelled healthy versus source-labelled diseased.” This does not establish disease identity in new images. COLD is image-level classification, not multi-plant detection. The [dataset card](https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification) declares CC BY 4.0 and the [source paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11170091/) describes collection with pathologist assistance. The extracted acquisition manifest also records that original-photo rights should be verified before production redistribution. No additional external data was acquired in this run.

Hash validation passed for all 815 extracted images. SHA-256 plus pHash/SIFT/RANSAC grouping found 3 duplicate pairs, leaving 812 distinct groups. Cross-source analysis in the prior external audit found no strict local match, but this is **not** proof of independent capture sessions. The derived, non-destructive manifest is `derived/binary_manifest.csv`; original images and ZIPs are unchanged.

| Internal split | Healthy | Source-labelled diseased | Total |
| --- | ---: | ---: | ---: |
| Train | 298 | 270 | 568 |
| Validation | 64 | 58 | 122 |
| Held-out test | 64 | 58 | 122 |

The split is duplicate-group-disjoint and deterministic. COLD does not provide capture-session or separate-site IDs, so the held-out test is **not a genuinely independent field/site test**.

## Model and measured results

EfficientNet-B0 ImageNet transfer learning; 224×224 full-frame input; classifier warm-up then partial fine-tuning; 10 epochs; seed 20261101; RTX 4050 CUDA. Mild augmentation was applied to training only. Best checkpoint was epoch 9. Full history, configuration and per-class scores are in `runs/cold_binary_research_v1/evaluation.json`.

| Internal split | Accuracy | Macro F1 | Confusion (true healthy, true source-diseased rows) |
| --- | ---: | ---: | --- |
| Validation (122) | 0.8770 | 0.8756 | `[[60,4],[11,47]]` |
| Held-out test (122) | 0.8934 | 0.8922 | `[[61,3],[10,48]]` |

Held-out healthy precision/recall/F1: 0.8592 / 0.9531 / 0.9037 (64). Held-out source-diseased precision/recall/F1: 0.9412 / 0.8276 / 0.8807 (58). Thirteen misclassified test rows, including ten diseased-labelled images called healthy, are enumerated in the evaluation JSON. These are **internal COLD results only**, not CEPA phone/field performance.

The separate calibration checkpoint uses validation-only temperature 1.2 and internal abstention threshold 0.58. Among 111/122 accepted validation images, accuracy was 0.9009. This is **not** external probability calibration and has not been validated on field scenes. Raw softmax is never presented as a calibrated field-disease probability.

## Guarded inference contract

`inference.py` loads the calibrated checkpoint once per process. It checks simple resolution, illumination, contrast and blur proxies. Only explicitly tagged `close_leaf` images can receive a research-only binary label. `field` images return `not_assessable`; no four named disease prediction, symptom box or plant count is produced. Image-quality thresholds are engineering heuristics, not separately validated rejection criteria. The module is not wired into the bulb worker, production backend or Flutter. One held-out COLD image was run through the CLI and returned `uncertain` (score 0.568 below 0.58), showing the abstention path works.

## Reproduce locally

From `C:\Cepa\onionAI project`:

```powershell
.\.venv\Scripts\python.exe -B plant_disease\classification\prepare_binary.py
.\.venv\Scripts\python.exe -B plant_disease\classification\train_binary.py
.\.venv\Scripts\python.exe -B plant_disease\classification\calibrate_binary.py
.\.venv\Scripts\python.exe -m unittest discover -s plant_disease\classification -p 'test_*.py' -v
.\.venv\Scripts\python.exe -B plant_disease\classification\inference.py <image-path> --scene-type close_leaf
```

Training regenerates only research-run outputs. Do not use the checkpoint for the four priority diseases or a field multi-plant claim.

## Release gates still missing

1. Botrytis and Downy have no verified, sufficiently numerous independent image-level source in the current approved set. The local detection ZIP classes remain quarantined for disease identity; COLD's 18 Purple examples are too few for a defensible four-class classifier, and its composite Stemphylium/Colletotrichum label cannot be split.
2. Public OnionNet advertises relevant classes but anonymous dataset export was not authorized and upstream image provenance was not established. A [new Zenodo onion leaf collection](https://zenodo.org/records/20254934) advertises 4,040 leaf images labelled only healthy/unhealthy, with no declared license visible on the record and no four-class labels; it was not downloaded. A [published Ethiopian study](https://link.springer.com/article/10.1007/s42452-025-06568-3) reports field images including Downy and Purple but says its dataset is available only from the corresponding author upon request.
3. Independent expert-adjudicated disease labels, source rights, capture-session/site metadata and a separate field-image test set are required. Multi-plant field results additionally need a validated crop/leaf detection or crop-selection strategy; an image classifier alone cannot identify individual affected plants.
4. Because these gates fail, production backend/Flutter integration and an APK claiming plant disease detection were intentionally not started. Existing bulb inspection remains untouched.
