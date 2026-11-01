# Verification results — 2026-09-10

- Automated regression suite: 17 tests passed (unittest test_pipeline).
- CPU inference with outbound socket connections blocked: passed (verify_demo.py).
- Existing IMG_E3893 image: one measured onion; not_assessable because an additional rotten detection is unassigned. Grades withheld and detection retained for review.
- Controlled IMG_E4843 image: success, one Yellow-Onion, URS, 100% URS, 0% Grade A. Diameter 129.78 mm under the existing nominal 50 mm calibration; this is not a caliper-validated measurement.
- real_images: all nine processed without exceptions. Four have no segmentation masks, three lack a reference, two have unconfirmed reference candidates. No assessed onions; percentages null.
- A visually inspected real photo contains no calibration square despite a model reference prediction. Added capture declaration to prevent this false positive from yielding size-based grades by default.
- Blank black PNG: not_assessable / no_segmentation_masks.
- Actual missing-reference example: preserved from real_images in missing_reference_real.json.
- Multi-onion IMG_E3920 image: three measured onions; single call per model, unique defect ownership. One unassigned rotten detection causes review status and withheld grades.
- Mixed actual controlled/corrupt-image batch: partial_success, one success, one error, percentages use only the assessed onion.
- Empty batch: not_assessable / empty_batch.
- Regression cases additionally cover invalid paths/folders, reference-only predictions, missing/empty masks, grading boundaries, all-failed batch, inference exceptions, wrong result schema, unequal onion-weighted percentages, normal-onion filtering, ambiguous defects, JSON serialization and escaped HTML.
- Local API: real loopback HTTP health/upload/invalid-upload routes tested with mocked analysis; actual inference verified separately.
- Matching standalone JSON/HTML reports generated and parsed/checked.
- Final single-image and real_images batch CLI commands executed successfully.
- Both existing checkpoint SHA-256 hashes remained unchanged. Original source backups are under backups/demo_fix_*/.
- No training scripts or dataset creation scripts were executed. No datasets or checkpoints were deleted/replaced.

Remaining validation: physically confirm the capture reference dimensions and compare estimated diameters to manual measurements. The capture declaration is operator-provided, not image-based proof of physical dimensions. No general bruise/cut detector, manual-review UI, or on-device mobile runtime is provided.
