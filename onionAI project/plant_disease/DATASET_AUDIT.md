# CEPA onion-plant disease datasets — read-only audit

Audited 31 October 2026. Sources were read directly from `data/source/app_onion_disease.zip` and `data/source/school_onion_disease.zip`; neither ZIP was extracted, changed, merged, or deleted. No model was trained. The only persistent output of this audit is this report. The ZIPs' `data.yaml` and `README.*.txt` identify Roboflow YOLOv8 exports, version 1, each declaring CC BY 4.0. That is a **publisher declaration**, not independent verification of rights to every upstream photograph.

## Executive finding

The advertised **2,411 ZIP image entries are not 2,411 independent originals**. The School export has 1,260 entries derived from 504 source filenames, with augmentation of training images. All 504 School source filenames also appear in the app export. After collapsing matching source IDs and verified visual near-duplicates, this audit finds **955 distinct image groups** by the method below. Only **699 groups have at least one decodable image with nonempty, syntactically valid five-field YOLO detection labels**. These are format-usable candidates, **not yet quality-approved training images**. The target of 1,500 unique originals is not met: at least **545 more** independent originals are needed; to reach 1,500 currently clean positive detection examples, the gap is **801**, before further manual rejection. Because provenance and scene IDs are absent, additional near-duplicates may remain; 955 should not be interpreted as a guaranteed count of independent photographic captures.

## Export identity and counts

| Export | Roboflow metadata | ZIP images | Train | Valid | Test | Source-filename groups | Missing labels | Empty labels | JPEG decode failures |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| app | `app-s6u4o/onion-disease-hmx1h-4gvff`, v1 | 1,151 | 806 | 231 | 114 | 1,149 | 0 | 220 (149/51/20) | 0 |
| School | `school-0xa1n/onion-leaf-disease-eh38e`, v1 | 1,260 | 1,134 | 98 | 28 | 504 | 0 | 0 | 0 |

The app README says no *export-time* augmentation. Its 1,151 JPEGs retain varied dimensions; 295 have a shorter side below 224 px and 26 have aspect ratio above 4:1. Visual inspection nevertheless found rotated/cropped composites among app-only files, so the export claim is not evidence that all app entries are independent originals. The School README says auto-orient, stretch-resize to 640×640, then three augmented training versions per source (flips, rotations and salt-and-pepper noise). All School images are 640×640 JPEGs. Its 1,134 training entries are 378 source groups × 3; validation has 98 groups and test has 28. The 28-image test set is too small for reliable seven-class field-performance claims.

## Class IDs and coverage

Both `data.yaml` files use the **same** ID/name mapping. Counts below are images containing at least one valid five-field box of that class; a multi-class image counts in more than one row. The last column collapses shared source filenames and verified near-duplicate groups across both ZIPs; it counts groups with a clean positive annotation for that class, but conflicting-label groups are still included pending review.

| ID | Declared class | app images | School entries | Deduplicated clean groups |
| ---: | --- | ---: | ---: | ---: |
| 0 | Botrytis Leaf Blight | 72 | 180 | 70 |
| 1 | Downy Mildew | 72 | 180 | 54 |
| 2 | Healthy | 140 | 358 | 131 |
| 3 | Purple Blotch | 294 | 180 | 225 |
| 4 | Rust | 72 | 180 | 69 |
| 5 | Stemphylium Leaf Blight | 211 | 180 | 170 |
| 6 | Xanthomonas Leaf Blight | 72 | 180 | 60 |

The app-only names add labeled examples mainly for Purple Blotch and Stemphylium; the other disease classes have roughly the same 72 app entries as the shared School source. The School class count of 180 for most classes is augmented-entry count, not 180 distinct original photos. The datasets are **ID-compatible**, but identical names/IDs do not establish that every box is semantically correct.

## Annotation integrity and visual quality

- Every JPEG decoded; every image had a same-stem `.txt` label file, and no unmatched label files were found.
- App: **220 empty label files** (train 149, valid 51, test 20). Empty cannot safely mean healthy: sampled empty-label images visibly contained leaf lesions. They require review as missing annotation versus intentionally negative.
- App: **87 images** contain **121 non-five-field lines** (train 69 images, valid 10, test 8). These lines have 7–21 fields and resemble YOLO segmentation polygons; they are not valid for the declared YOLO object-detection export without deliberate polygon-to-box conversion and validation. Thus only 844 app image entries have nonempty, all-five-field labels. School: all 1,260 entries have nonempty five-field labels.
- App: 425 box edges exceed [0,1] by at most **0.0000603** due to coordinate rounding. No edge exceeded 0.001 and no nonfinite, nonpositive-size, or invalid class-ID box was found. These tiny overflows should be clipped when curating labels, not counted as grossly invalid annotations. School had no numeric/box-boundary errors.
- Same-class box overlap is extensive: **222 app images** and **685 School entries** have at least one same-class pair with IoU > 0.5; 26 app and 124 School entries exceed IoU > 0.8. Some overlap may be legitimate nested symptom regions, but sampled images show repeated broad leaf boxes around small spots and need human review to remove duplicate/inconsistent targets. Examples include app `BBlight_3` (124 boxes) and School `BBlight_3` (124 boxes).
- Visually sampled annotated images show a **mixture** of tight lesion boxes, entire leaf/blighted-zone boxes, and broad healthy-leaf regions. These are **not consistent whole-plant boxes**. A sampled Healthy image includes a bulb/foliage scene, and some School images show synthetic noise/black rotation margins. App images include watermarks and very narrow crops (for example a sampled Downy Mildew frame of 400×48 px). Review crop identity, label correctness, background artifacts and box scope with an onion-pathology expert before training.
- Some photos visibly contain several onion leaves/field clumps, including app-only field views such as `p-14-_png0new_png` and `s-2-_jpg`. A leaf is not necessarily a separate plant, and **neither dataset has plant-instance IDs or whole-plant annotations**. Multiple-plant coverage and plant counts cannot be verified quantitatively from these labels; a detector trained as-is would count *annotated regions*, not plants.
- Two same-source app entries conflict with the School labels: `XBlight_70_jpg` and `XBlight_75_jpg` each have an extra app copy labeled class 5 (Stemphylium) while other copies/School use class 6 (Xanthomonas; the latter image also has Healthy). The near-duplicate clustering reveals **25 clean image groups with differing class sets** across copies. These must be adjudicated, not resolved by majority vote or filename.

## Duplicate and leakage audit

Method: SHA-256 of encoded JPEG bytes for exact duplicates; strip Roboflow `.rf.<32-hex>` suffixes to group shared source filenames; then calculate orientation-aware 64-bit perceptual hashes over app source groups. Candidate pairs with Hamming distance ≤16 were accepted as visual near-duplicates **only** with SIFT/RANSAC verification (at least 10 spatial inliers and ≥55% inlier ratio). Union-find clustered confirmed pairs. This catches resized/rotated/renamed copies but can miss aggressive crops or images from the same capture session; it is a reproducible dedup criterion, not ground-truth provenance.

| Stage | Count |
| --- | ---: |
| All ZIP image entries | 2,411 |
| Distinct encoded JPEG SHA-256 values | 2,388 |
| Exact duplicate groups / redundant entries | 22 / 23 |
| Exact cross-dataset byte matches | 0 (different preprocessing/encoding) |
| School source IDs found again in app | **504 / 504** |
| Combined source-name groups before visual near-dedup | 1,149 |
| Candidate app source-pairs at perceptual threshold | 1,838 |
| SIFT/RANSAC-verified near-duplicate pair links | 257 |
| **Distinct image groups after confirmed dedup** | **955** |
| **Groups with at least one clean positive detection label** | **699** |

The exact-byte audit found 12 duplicate groups spanning splits. At the source-name level, **218** shared School/app images have different split assignments. After near-duplicate clustering, **235** groups span train/valid/test across the combined exports (**227** have clean positive labels). Therefore neither export's existing split can be treated as an independent held-out evaluation set after combining or comparing them. The School-only source names did not cross its own splits, but its original sources are present in app under other split names. A new grouping by verified original scene/capture must precede train/validation/test allocation; augmented variants must follow the group's split.

The measured 955 groups include 256 groups with no clean positive detection label. Some may be genuine negatives, but the sampled empty-label lesion images and mixed polygon format prevent treating them as usable negatives without review. The 699 clean-positive count remains optimistic because it includes ambiguous boxes and the 25 label-conflict groups.

## Recommendations — approval gate

1. **Versions to use:** neither ZIP should be trained *as-is*. Use the **app v1 images as the primary unaugmented candidate pool**; use **School v1 as a same-source annotation reference**, not as 1,260 additional originals. Exclude School augmented entries from any claim of independent image count. Resolve source-level duplicates and build new leakage-safe splits only after curation. No files have been merged now.
2. **Classes:** prioritize four well-defined disease-region labels: Botrytis Leaf Blight, Downy Mildew, Purple Blotch, Stemphylium Leaf Blight. Keep Rust and Xanthomonas labels **quarantined for expert review** rather than silently relabeling them as one of the four or treating their images as negative. Do **not** train a lesion detector to infer “healthy” from no detection. Healthy may be a separately validated region/background/suitability label after its boxes are reviewed. This is a proposed training scope, not a disease-class decision already applied to data.
3. **Mapping:** the exported seven-class ID/name maps are already identical (0–6 above). No cross-dataset class-ID remap is necessary. If training only the four priority diseases, remap **only after** physically excluding/curating non-target-class images and correcting mixed-class frames; preserve original IDs in the untouched source ZIPs. Do not map Rust/Xanthomonas to generic blight or map Healthy to absence-of-detection.
4. **Corrections:** adjudicate the 25 conflicting duplicate groups (especially `XBlight_70_jpg` and `XBlight_75_jpg`); inspect the 220 empty-label images; convert or reannotate 121 polygon lines in 87 app images; clip tiny rounded edge overflow; remove duplicate/nested boxes where they target the same symptom; standardize whether each target is a lesion, blighted leaf region, or healthy region; reject tiny/narrow, irrelevant-bulb, watermarked, or augmentation-artifact images as needed. Have a domain expert review disease class labels and multi-disease frames. Keep a provenance manifest for each retained original.
5. **More data:** yes. Even the optimistic 955 distinct groups are **545 short** of 1,500 independent originals, and the 699 format-clean positives are **801 short** of 1,500 usable labeled examples. Collect/annotate at least that many genuinely new field photos, with stronger coverage for Botrytis and Downy Mildew, multiple plants and lighting conditions, explicit plant-instance/region semantics, and an untouched external test collection. The actual required collection will likely be larger after expert rejection and residual duplicate discovery.

**No dataset modifications, model training, merging, augmentation, bulb-pipeline changes, backend changes, or deployment occurred. Await approval and a curation/data-collection decision before proceeding.**
