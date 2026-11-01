# OnionAI — SIH 2026 / PS 26031

Offline image assessment using the existing defect and segmentation checkpoints.
No training or model replacement is needed. All paths are based on config.py's location.

## Windows demo

From the project folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe onion_pipeline.py "Onion Segmentation.v7-full.yolov11\test\images\IMG_E4843_JPG.rf.e7225a32faf97260367aa209d95b43ad.jpg" --reference-confirmed
.\.venv\Scripts\python.exe batch_grading.py real_images
.\.venv\Scripts\python.exe -m unittest test_pipeline -v
.\.venv\Scripts\python.exe local_api.py
```

JSON and matching standalone printable HTML are saved under reports/ with unique report IDs.
Use --output reports/demo.json for a chosen filename (an existing chosen file is overwritten).
Open the matching HTML in a browser and print to PDF if needed.

## Capture and interpretation

Use the actual 50 x 50 mm reference, fixed overhead camera, even lighting, separated onions,
and a common plane. Do not use an arbitrary object as calibration. Missing reference or masks
means not_assessable. The supplied casual real_images may legitimately be unassessable.
Grading also requires --reference-confirmed, declaring that the capture actually used that reference.
Omit this flag for casual real_images. A predicted reference alone cannot establish physical dimensions;
verification found a false-positive reference on a casual photograph. This flag is a capture declaration,
not a new calibration method. A batch declaration applies to every image; use only for controlled batches.
Unconfirmed diameters are explicitly unverified estimates and grades/percentages are withheld.

45–65 mm inclusive and no supported defect gives Grade A; other assessed onions are URS.
These configurable prototype rules are not an official agricultural standard.
Damage means double_split only. Bruising/cuts are not detected.
Diameter uses maximum axis-aligned mask width/height, not a validated physical metrology method.
Record manually measured diameters to establish demo measurement error.

Defects are assigned once to the strongest spatial candidate. Ambiguous/unassigned defects
retain box, confidence and candidate scores in review_defects. Any unresolved defect withholds
the whole image's grades; its measurements remain available. Recapture or review that image.
This conservative policy prevents uncertain associations from inflating Grade A.
No manual-review override is implemented.

Summary defect_counts count assessed onions exhibiting each defect, not detector boxes.
Categories can overlap. all_defects_detected and detected_defect_totals count raw supported
detections, including detections on unassessable images. Percentages use assessed onions only;
zero assessed onions produces null percentages. Batch status may be partial_success.
Batch totals assume different onions in each image; repeated views are not deduplicated.

## App contract

POST /analyze accepts raw JPEG/PNG image bytes (not multipart) with Content-Length, maximum 20 MiB.
Send X-OnionAI-Reference-Confirmed: true only when the actual 50 x 50 mm reference was used.
GET /health checks server availability; it does not run model inference.
Run local_api.py --host 0.0.0.0 to allow a phone on the same trusted network to call the local PC.
The API is a single-worker demo service, not an Internet deployment. Models are cached per process.
This is local-PC inference, not on-device mobile inference.

```powershell
curl.exe -H "Content-Type: image/jpeg" --data-binary "@real_images/WhatsApp Image 2026-09-10 at 1.32.37 PM.jpeg" http://127.0.0.1:8000/analyze
```

Image responses contain schema_version, report_id, timestamp, models, grading_rules, status,
failure, calibration, per-onion records, review_defects, and summary.
Use summary.grade_a_count / summary.urs_count for images. Batch aggregates are top-level.
status is success, not_assessable, or error; batch also supports partial_success.
A failure is not a zero-quality assessment.

## Moving to another computer

Keep the two checkpoint paths and the source files in the same relative layout. Datasets are
not required for inference. Install a compatible Python environment using requirements-demo.txt;
prepare dependencies in advance (or a platform-compatible wheelhouse for offline installation).
The existing venv uses Python 3.13 and a CUDA PyTorch build; copying a venv between machines is
not a portable installation. Runtime defaults to CPU; set ONIONAI_DEVICE=0 for the existing GPU.
Ultralytics offline mode and disabled automatic installation are configured before model import.

Dataset creation and training scripts are historical utilities, outside the demo entry points.
Do not run them for the demo: dataset creation utilities remove/rebuild their destination datasets.

## Verification evidence

Run `python -B verify_demo.py` in the prepared environment for real-checkpoint offline smoke checks.
See reports/verification/verification_summary.json and TEST_RESULTS.md for recorded results.
The original IMG_E3893 test image is now retained as a review case: an unassigned rotten detection
withholds grading. The demo command above uses a successfully assessed controlled sample instead.
