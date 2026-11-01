# CEPA plant-disease final dataset status

**Not training-ready.** Automated geometric screening and pilot visual inspection cannot verify disease identity, complete symptom annotation, source capture independence, or upstream photograph rights. No expert-confirmed positive examples are recorded. The YOLO directory is a **provisional staging set**, not an approved training set.

## Reconciled local inventory

- Distinct audited visual groups: **955** (not guaranteed independent camera captures).
- Image/class decision rows: **1035**; pilot visual rows: **24** across 20 groups.
- Structurally staged groups: **188**; quarantined groups: **767**.
- Expert-confirmed, training-usable unique originals: **0 verified**. This is an evidence count, not a claim that every other image is bad.
- Shortfall to 1,500 expert-confirmed usable originals: **at least 1,500** on present evidence. Even the optimistic 955 visual groups are at least 545 short before exclusions; the historical 699 format-valid candidates are at least 801 short.

## Automated decisions

- KEEP: 180 rows
- CORRECT: 10 rows
- REJECT: 0 rows
- NEEDS_EXPERT_REVIEW: 845 rows

## Provisional staging counts (not approved)

- Botrytis Leaf Blight: 11 groups
- Downy Mildew: 1 groups
- Purple Blotch: 98 groups
- Stemphylium Leaf Blight: 80 groups
- Train / validation / test: 151 / 18 / 19 groups.

Source copies and verified near-duplicates are kept under one audited group ID. Split assignment hashes that ID; no group is assigned to multiple splits. Residual unrecognized near-duplicates and same-capture sessions remain possible.

## Corrections and limits

- Derived labels with only <=0.001 normalized coordinate-edge clipping: 75. Source labels remain untouched.
- Overlap, broad/tiny boxes, mixed polygon files, empty labels, class conflicts and poor-quality proxies are **not** deleted or automatically fixed. They remain in the manifest and quarantine report.
- The original 699-versus-697 strict-format count discrepancy remains documented in REVIEW_COUNT_RECONCILIATION.md; this run uses the reproducible 955-group inventory.
- Both ZIP hashes were verified against review/summary.json. Publisher-declared CC BY 4.0 is recorded, but upstream image rights are unverified. No external dataset was downloaded or counted. Research leads and licensing cautions are in PUBLIC_SOURCE_CANDIDATES.md.
- The pilot showed nested/broad boxes and class conflicts; automated review was made conservative. No disease classifier or pathologist assessment was available.

## Training gate

Do not train from DATASET.yaml yet. Resolve class identity, annotation completeness, rights, and capture provenance; then promote approved groups in a separate signed manifest and rerun validation. No training command is provided while this gate fails.

## Validation results

- Structural status: **STRUCTURAL_CHECKS_PASSED**; training-ready: **no**.
- Missing/malformed/invalid/leakage errors: **0**.
- Cross-split pHash candidate pairs: **2**; SIFT-verified cross-split pairs: **0**.
- Quality flag counts are in VALIDATION_RESULTS.json.

| Provisional class | Train | Validation | Test | Total groups |
| --- | ---: | ---: | ---: | ---: |
| Botrytis Leaf Blight | 8 | 1 | 2 | 11 |
| Downy Mildew | 1 | 0 | 0 | 1 |
| Purple Blotch | 82 | 9 | 7 | 98 |
| Stemphylium Leaf Blight | 62 | 8 | 10 | 80 |

Class totals overlap where a single image has multiple annotated classes. None are expert-approved.

- Warning: Downy Mildew has no provisional validation and/or test example.
- Warning: At least one priority class has fewer than 20 staged groups.
