# CEPA visual review count reconciliation

Investigated 31 October 2026. This is a **read-only reconciliation** of [DATASET_AUDIT.md](../../DATASET_AUDIT.md), [generate_review.py](generate_review.py), the two original ZIPs, and the generated [manifest.json](manifest.json)/[review_sheet.csv](review_sheet.csv). No original image, annotation, reviewer decision, or review asset was changed. No image was approved and no model was trained.

## Executive finding

The discrepancy is **not yet fully attributable to two named images**. The original audit saved aggregate results but **did not save its executable counting code, per-group membership, or 699-ID manifest** anywhere in the project. Its written inclusion rule is clear; its exact operational treatment of mixed-format labels and deduplication ties cannot be recovered from aggregate counts alone. Naming two “responsible” IDs would be guesswork. The review generator is reproducible and exposes its IDs. Both processes report **955 visual groups** and **257 SIFT/RANSAC-verified near-duplicate links**, but the generator's strict selector yields **697**, versus the audit's stated **699**. The class-wise difference is exactly **+1 Purple Blotch and +1 Stemphylium** in the audit; the other five class-group counts match. A different group partition or two inclusions under an unstated audit edge case remain possible. Matching total links does **not** prove identical linked pairs or group memberships.

The **711-group package** is a conservative review superset, not an assertion that 711 are format-valid. It contains the generator's 697 strict groups plus 14 additional groups with valid detection rows mixed with polygon-style rows. It is **not a review of every potentially salvageable original**: 244 other visual groups, containing 258 app source IDs, have no review sheet/contact sheet yet and may include recoverable polygon-only or empty-labelled images.

## 1. Inclusion rules, as far as the saved evidence permits

### Original audit — documented rule, not recoverable code

`DATASET_AUDIT.md` states that it:

1. Read both ZIPs directly; grouped Roboflow source filenames by removing `.rf.<32 hex>`; counted School's augmented copies as the **same source**, not new originals.
2. Used image-byte SHA-256, an orientation-aware 64-bit perceptual hash (candidate Hamming distance <=16), then SIFT/RANSAC verification (>=10 inliers and >=55% inlier ratio) to union verified near-duplicates. It reported **955** final groups.
3. Counted a group if it had at least one decodable image with a **nonempty, syntactically valid five-field YOLO detection label**. It separately reported 844 app image entries with nonempty **all-five-field** labels, 87 app images containing non-five-field lines, and all 1,260 School entries as nonempty five-field. It reported **699** qualifying groups and class counts 70/54/131/225/69/170/60 for IDs 0–6.

The report does **not** specify the exact pHash image preprocessing/interpolation, source representative/tie handling, the code's precise label parser for an image mixing five-field and polygon lines, or its list of group IDs. No saved audit script or 699-ID list was found under `C:\Cepa`. Thus the *written* inclusion rule can be stated exactly, but an **exact per-image reconciliation against the original implementation cannot be verified** from the available artifacts.

### Visual review generator — executable rule

`generate_review.py`:

1. Groups app and School entries by lowercase stem after stripping Roboflow's `.rf.<32 hex>` suffix. It requires all 504 School source IDs to occur in app and finds 1,149 app source IDs.
2. Uses the first app ZIP image per source ID, scales to at most 640 px, converts to grayscale, computes D4 orientation 64-bit pHashes from 32×32 DCTs (median excluding DC), tests pairs at Hamming <=16, and confirms with SIFT/RANSAC as above. It sees **1,842 pHash candidate pairs**, **257 verified links**, **955 groups**. The audit reported 1,838 candidate pairs: this four-pair difference is direct evidence that its unpublished preprocessing or pair selection is not byte-for-byte reproduced, even though aggregate group/link totals match.
3. A **strict-format group** needs at least one member with a nonempty label whose **every** line has five parseable fields, integer class 0–6, finite coordinates and positive width/height. This yields **697** groups. A strict group may still have another *copy* with polygon/mixed labels.
4. If a group has no strict member but at least one valid detection row in a label that also has non-five-field rows, it is a **mixed-format-extra group**. This yields **14** more, all flagged for review, giving **711** reviewable groups. The generator does not automatically convert the polygon lines or accept such a group as a clean training sample.

| Class ID | Class | Original audit clean groups | Generator strict groups | Difference | Generator mixed-format extras |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 | Botrytis Leaf Blight | 70 | 70 | 0 | 0 |
| 1 | Downy Mildew | 54 | 54 | 0 | 0 |
| 2 | Healthy | 131 | 131 | 0 | 0 |
| 3 | Purple Blotch | 225 | 224 | +1 in audit | 8 |
| 4 | Rust | 69 | 69 | 0 | 0 |
| 5 | Stemphylium Leaf Blight | 170 | 169 | +1 in audit | 6 |
| 6 | Xanthomonas Leaf Blight | 60 | 60 | 0 | 0 |

Class counts overlap because one image may have multiple classes. The two one-group class differences are **not proof** that one of the eight Purple and one of the six Stemphylium mixed extras were the audit's missing IDs; a difference in near-duplicate cluster membership could produce the same totals. Their exact original-audit IDs remain **unidentifiable without the original 699-ID list or code**. Do not silently label any two mixed groups as the answer.

## 2. Exact 14 IDs added by the review generator

Each group below has valid five-field detection row(s), but **no copy with an entirely clean, nonempty five-field label**. The same label file also contains polygon-style rows (7–21 fields). These are the exact `+14` relative to the generator's strict count, **not** an identified `+14` relative to the original audit.

| Review image ID | Source ID(s) | Detection class |
| --- | --- | --- |
| `G3f3483e7f967` | `1-40-_png`; `s-39-_png` | 5 Stemphylium |
| `Gd5429fe46d97` | `3-6-_png` | 3 Purple Blotch |
| `G96d052d42ff8` | `p-21-_png0new_png` | 3 Purple Blotch |
| `Gc1a584626eb5` | `p-23-_png0new_png` | 3 Purple Blotch |
| `Gd59bb7f7b660` | `p-62-_png0new_png` | 3 Purple Blotch |
| `G1466ea38f476` | `p-87-_png0new_png` | 3 Purple Blotch |
| `G6fbfd8448e1d` | `p-88-_png0new_png` | 3 Purple Blotch |
| `Gfddd51e105b4` | `p-94-_png0new_png` | 3 Purple Blotch |
| `G7528c41778a2` | `p-97-_png0new_png` | 3 Purple Blotch |
| `Gece420841401` | `s-2-_jpg2new_png` | 5 Stemphylium |
| `G0ceb666b8ed5` | `s-39-_png2new_png` | 5 Stemphylium |
| `G8ea06d84d01c` | `s-4-_jpg0new_png` | 5 Stemphylium |
| `G133cdc5948c0` | `s-48-_png0new_png` | 5 Stemphylium |
| `Ga6796b8cb47a` | `s-62-_png0new_png` | 5 Stemphylium |

`G3f3483e7f967` additionally has a polygon-only source copy (`s-39-_png`). The exact ZIP member paths for all copies are in `manifest.json`.

## 3. Polygon/detection incompatibility

Across the app ZIP, the audit's **87 images with non-five-field lines** break down in this reproduction as follows:

| Situation | Image files | Treatment |
| --- | ---: | --- |
| Mixed five-field detection **and** polygon-style lines, in the 14 extra groups | 14 | Review-only; detection boxes rendered, polygon rows not converted |
| Mixed five-field detection **and** polygon-style lines, but group has another clean copy | 2 | Group remains strict via clean copy; inspect incompatible copy separately |
| Polygon-only files inside strict groups | 6 | Group remains strict via another clean copy; polygon file is not detection-format clean |
| Polygon-only file inside one mixed extra group | 1 | Review-only |
| Polygon-only files outside the 711 package | 64 | Not displayed; potentially salvageable only after deliberate annotation review |
| **Total** | **87** | |

The two mixed-file IDs inside otherwise strict groups are **`G92e1139111b8`** (`3-64-_png` copy) and **`Gef7b26c60777`** (`p-8-_png` copy), both Purple Blotch. All **16 mixed files** contain incompatible *annotation formats* for a plain YOLO detection label: five-field boxes and 7–21-field polygon-like rows coexist. This is a parser/training-format incompatibility, **not evidence of conflicting disease classes**: the class IDs on the five-field and polygon-style rows match within every mixed file inspected. Whether their regions are duplicates or different symptoms requires visual review. Do not silently discard polygons, auto-convert them, or count their five-field subset as fully annotated.

## 4. Coverage of the 711-group package

- Verified package: **711 distinct `image_id`s**, **711 annotated derivatives**, **36 class-wise contact sheets**, **791 class-review CSV rows**; every CSV link resolves. All 791 rows still say `Unreviewed` with a blank `reviewer_decision`.
- The package includes every group identified by the generator as having at least one valid five-field detection row, even when mixed with polygon lines. Therefore it is a conservative superset for **that particular detection-row criterion**; it does not claim all 711 are clean or approved.
- It **does not include all potentially usable originals**. From the 955 visual groups, **244 groups** are absent from the contact sheets. They comprise **258 app source IDs**: **194 empty-label-only source IDs** and **64 polygon-only source IDs**. Some empty-label images visibly show lesions according to `DATASET_AUDIT.md`; some polygon-only annotations may be deliberately converted/reannotated. Neither category can be called unusable or healthy without human inspection. The 244-group count is at visual-group level; 194/64 are source-ID counts, not additive group counts.
- All 1,149 app source IDs are accounted for: **891** represented by the 711 review groups, **258** in the presently undisplayed 244 groups. School's 504 source IDs are contained in the app source set, so the School export adds no new source ID. This is a source-inventory check, **not** a guarantee that every independent camera capture was discovered or displayed.

## 5. Recommended review disposition (no decision applied)

1. **Enter manual visual review now:** all **697 strict-format groups**, starting with the four priority diseases. They are merely syntax-valid; inspect class diagnosis, complete symptom coverage, geometry, duplicates, focus and provenance. Quarantined-class rows within them remain quarantined for class-policy/expert review, not automatically approved or remapped.
2. **Enter a separate mixed-format adjudication queue:** all **14 extra IDs** above, plus the mixed/polygon copies in the two named strict groups and six other strict groups. Resolve whether the polygon and box rows describe the same target and whether a single consistent symptom-region annotation can be derived. Until then, exclude these *copies* from a clean detection training set; keep the images available for review.
3. **Keep the 244 undisplayed groups in a recoverability queue:** 64 polygon-only source IDs need deliberate format/region review; 194 empty-label-only source IDs need inspection as possible missing labels or genuine negatives. Do not mark them rejected, healthy, or approved by absence from the package. If the objective is a review of **all potentially usable images**, generate a separate contact-sheet pass for these groups after approving that expanded scope.
4. **Reconcile the original 699 before final acceptance accounting:** obtain the original audit's executable selection/group manifest if available; otherwise rerun a single versioned selector and publish a full 955-group manifest with membership and per-copy label states. Treat 699 as an **unreconciled historical aggregate**, not a reason to cherry-pick two IDs or adjust counts manually. Re-evaluate the 1,500-image shortfall only after expert review and this inventory reconciliation.

## Integrity check

Original ZIP SHA-256 values still match the review package's `summary.json`: app `a844d7486a5e9213aaa30d303cee207be9ea66a5988a376b1bd71b069250e077`; School `82636bfbd50485d73237a3490adfd349b3938fc9023fd7501c5af8ea83934a73`. The review CSV remains 791 `Unreviewed` rows with no decisions. This investigation wrote **only this document**.

**Approval gate:** no annotation correction, class remap, expanded contact-sheet generation, dataset acquisition, or training has been applied. Awaiting approval.
