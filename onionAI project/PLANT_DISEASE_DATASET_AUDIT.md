# CEPA onion plant disease model: dataset gate

Audit date: 2026-10-31. This is research and readiness documentation, not a trained model or a production diagnosis.

## Local environment

- Separate bulb pipeline: `onion_pipeline.py`, its two existing checkpoints, and `onion_worker.py` remain unchanged.
- Local `.venv` runs Python 3.13.15, PyTorch 2.14.0+cu130, Ultralytics 8.4.144, OpenCV 5.0.0; CUDA sees an RTX 4050 Laptop GPU with 6 GiB VRAM.
- No onion *plant disease* dataset, training script, or checkpoint exists in this project. About 181 GiB free on C: was observed at audit time.
- Existing worker has one bulb-only job path: it polls `/api/ml/jobs/next`, downloads the image, calls `onion_pipeline.analyze_image`, and submits the raw result. Backend `ml_jobs` and `batches` have no inspected inspection-mode field; `ml_results.py` normalizes bulb-specific onions/defects only for `status == "assessable"`.

## Candidate data (not yet approved as training-ready)

| Source | Published task / coverage | Published license | Limitation |
| --- | --- | --- | --- |
| [School / Onion Leaf Disease](https://universe.roboflow.com/school-0xa1n/onion-leaf-disease-eh38e) | Object detection; 504 project images; seven labels: Healthy, Rust, Botrytis Leaf Blight, Downy Mildew, Purple Blotch, Stemphylium Leaf Blight, Xanthomonas Leaf Blight | CC BY 4.0 on project page | v1 export is 1,260 images after augmentation, with just 28 test images (2%). Per-class counts, annotation accuracy, source provenance, multiple-plants-per-frame coverage, and cross-split near-duplicates require inspection. |
| [School / Onion Disease Capstone Final](https://universe.roboflow.com/school-0xa1n/onion-disease-capstone-final) | Object detection; 495 project images; same seven labels; published model page says v2 has 1,291 version images | CC BY 4.0 on project page | Likely overlapping/repackaged with the School dataset above, but overlap is unverified. Do not combine them as independent data. |
| [Object Detection Dataset / Onion Leaf Disease](https://universe.roboflow.com/object-detection-dataset-9n0c2/onion-leaf-disease-rkhzj/dataset/1) | Object detection; 2,000 images; healthy, iris yellow spot, generic leaf blight, purple blotch | CC BY 4.0 on project page | Does not distinguish Stemphylium, Botrytis, or Downy Mildew. Version stretches images to 640x640. Not a direct match to the five proposed classes. |
| [Aditya / onion_stemphylium_purple_blotch](https://universe.roboflow.com/aditya-rias5/onion_stemphylium_purple_blotch) | Object detection; 448 images; stage-specific purple blotch and Stemphylium labels | CC BY 4.0 on project page | No healthy, Downy Mildew, or Botrytis; cannot safely merge without auditing provenance and label semantics. |
| [COLD onion leaves on Hugging Face](https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification) and [original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11170091/) | Image classification; 815 raw images and 4,502 augmented images; healthy, Iris yellow virus, a combined Stemphylium/Colletotrichum class, purple blotch | CC BY 4.0 on dataset card | No bounding boxes. Only 18 *raw* purple-blotch examples. Cannot be used as a multi-region detector without new annotation. |
| [TOM2024](https://data.mendeley.com/datasets/3d4yg89rtr/1) | High-resolution field images across onion, maize, tomato; class/crop grouping and cropped labeled images | CC BY 4.0 on repository page | Published labels are image/crop categories, not verified disease-region boxes. Different disease taxonomy; not directly interchangeable. |
| [YOLO-ODD research paper](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2025.1551794/full) | 1,000 original field images with bounding-box annotations for healthy, Anthracnose, Purple Blotch, Stemphylium blight, Twister disease | Article CC BY | Paper says raw data will be made available by authors; no directly verified downloadable annotation bundle. Different taxonomy. |

Kaggle was searched, but no candidate with a verifiable onion-specific bounding-box export, class coverage, provenance, and license was established. Do not substitute another crop's disease labels.

## Provisional class proposal and decision gate

The five requested labels (Healthy, Purple Blotch, Downy Mildew, Stemphylium Leaf Blight, Botrytis Leaf Blight) are present on the School detection project, but they are **not final training classes** until the exported image/label pairs are inspected. The two additional published labels (Rust and Xanthomonas Leaf Blight) must not be silently relabeled or ignored without checking counts and mixed-label images. A healthy box, if present, denotes a localized annotated region; absence of disease boxes must not be called healthy. Box count is symptomatic/annotated-region count, not plant count.

The direct public download endpoint returned HTTP 403 from this environment. No dataset was downloaded, no packages were installed, and no training or integration changes were made.

To unblock, obtain a YOLOv8-format ZIP export of **one** School project/version (preferably original, unaugmented images plus any source/split metadata) through its public project page and place it under a new `plant_disease/data/source/` directory. Do not provide an API key in chat. The export must be audited for image validity, class counts, box geometry, visual label quality, duplicate/near-duplicate images across splits, and multi-plant field examples before training. If the export cannot support a credible held-out test, collect and annotate additional original CEPA field photos before claiming field performance.

After that gate: prepare leakage-safe splits by original capture, train a separate small YOLO detector on CUDA in a new `plant_disease/` tree, evaluate per-class precision/recall/mAP and a confusion matrix on held-out original field images, and only then add independent inference plus an explicit backend/worker mode contract. Bulb jobs must continue to use the current endpoint/result path unchanged. No Flutter integration or deployment is included in this stage.
