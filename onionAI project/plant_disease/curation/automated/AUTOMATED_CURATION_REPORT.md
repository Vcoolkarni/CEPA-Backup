# CEPA automated dataset curation — quality-screen report

This is **automated triage, not annotation approval or disease diagnosis**. The original ZIPs, source labels, human review decisions, class mappings and models were not changed. Counts below are reproducible suggestions from `run_quality_screen.py` and `thresholds.json`.

## Scope and result

- Processed **955 distinct visual groups** and **1035 class-review rows** across all three queues.
- **Immediate focused human-verification queue: 156 image groups / 182 rows.** These have conflicting/borderline geometry, mixed format, or compounded/severe quality warnings. This is the immediate triage workload, not the total eventual annotation workload.
- **Deferred recoverability/quarantine queue: 445 groups / 487 rows.** These are not approved or training-ready. In total, **595 groups** still have an explicit eventual human-verification requirement, before any expert spot-check of likely usable rows.
- Automated categories are suggestions only; they do not update `queue_reviews.csv`. Source licences remain publisher-declared CC BY 4.0 with upstream rights unverified.

| Suggested category | Unique groups* | Review rows |
| --- | ---: | ---: |
| Likely usable | 360 | 366 |
| Needs correction | 258 | 258 |
| Reject candidate | 9 | 9 |
| Requires human verification | 328 | 402 |

*Group category uses the most cautionary of its class-row suggestions. One multi-class group may have different row suggestions.

## Class-wise row statistics

| Class / hint | Rows | Likely usable | Needs correction | Reject candidate | Immediate human rows | Eventual human rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Botrytis Leaf Blight | 70 | 43 | 0 | 0 | 27 | 27 |
| Downy Mildew | 54 | 20 | 0 | 3 | 34 | 34 |
| Healthy | 131 | 0 | 0 | 0 | 10 | 131 |
| Purple Blotch | 256 | 184 | 32 | 0 | 48 | 72 |
| Purple Blotch; Stemphylium Leaf Blight | 1 | 0 | 1 | 0 | 0 | 1 |
| Rust | 69 | 0 | 0 | 0 | 1 | 69 |
| Stemphylium Leaf Blight | 211 | 119 | 42 | 6 | 56 | 92 |
| Unlabelled / empty | 183 | 0 | 183 | 0 | 0 | 183 |
| Xanthomonas Leaf Blight | 60 | 0 | 0 | 0 | 6 | 60 |

## Flagged group counts

A group is counted once per issue type; issues overlap and are not confirmed errors.

| Issue | Groups |
| --- | ---: |
| `symptoms_may_be_unclear` | 301 |
| `small_box` | 238 |
| `minor_coordinate_overflow` | 226 |
| `low_resolution` | 215 |
| `empty_label` | 208 |
| `same_class_overlap` | 200 |
| `blur_proxy` | 147 |
| `large_box` | 134 |
| `polygon_annotation_rows` | 83 |
| `dense_annotation_pattern` | 82 |
| `poor_illumination_proxy` | 29 |
| `conflicting_class_assignments` | 26 |
| `very_high_same_class_overlap` | 24 |
| `severe_image_quality_proxy` | 17 |
| `mixed_detection_polygon_format` | 16 |
| `background_like_box_proxy` | 11 |
| `low_contrast_proxy` | 7 |
| `near_duplicate_same_class_boxes` | 1 |

## Configured thresholds

All values are in `thresholds.json`. They are intentionally conservative review triggers, not validated quality cutoffs or disease-class accuracy estimates.

| Threshold | Value |
| --- | ---: |
| `duplicate_box_iou` | 0.95 |
| `overlap_box_iou` | 0.5 |
| `very_high_overlap_iou` | 0.8 |
| `cross_class_overlap_iou` | 0.7 |
| `large_box_area_fraction` | 0.5 |
| `small_box_area_fraction` | 0.0001 |
| `small_box_min_pixel_side` | 12 |
| `minor_coordinate_overflow` | 0.001 |
| `low_resolution_short_side_px` | 224 |
| `severe_low_resolution_short_side_px` | 96 |
| `blur_laplacian_variance_640` | 35.0 |
| `severe_blur_laplacian_variance_640` | 8.0 |
| `dark_mean_gray` | 45.0 |
| `bright_mean_gray` | 215.0 |
| `severe_dark_mean_gray` | 20.0 |
| `severe_bright_mean_gray` | 245.0 |
| `low_contrast_gray_std` | 22.0 |
| `dense_box_count` | 25 |
| `background_proxy_min_frame_green_fraction` | 0.12 |
| `background_proxy_max_box_green_fraction` | 0.015 |
| `background_proxy_max_box_edge_fraction` | 0.02 |
| `background_proxy_min_box_area_fraction` | 0.02 |

## Method, limitations and recommended action

- All source label rows were inspected per group/copy. Geometry flags use app source copies, not repeated School augmentations. Image blur/lighting/resolution use the chosen representative image. A different source copy might be clearer; inspect originals before rejection.
- A high IoU is a *review flag*, not an automatic duplicate deletion: adjacent or nested symptoms can legitimately overlap. `background_like_box_proxy` uses green fraction plus low edge density and can falsely flag brown/necrotic tissue or soil; it never alone removes a box.
- `symptoms_may_be_unclear` is an image-quality proxy only. No validated onion-disease classifier, pathology confirmation, or whole-plant detector was used. The tool cannot establish that a Botrytis/Downy/Purple/Stemphylium label is biologically correct. 'Likely usable' means **no immediate blocking flag under these triage rules**; advisory overlap, small-box, rounding, blur or resolution flags can still be present. It is not training-ready or disease-confirmed.
- Healthy, Rust and Xanthomonas rows remain quarantined and require human/expert verification. Empty labels are not interpreted as healthy. Polygon-only/mixed labels are not converted into boxes. Original source attribution and licence declarations remain in both manifests and each suggestion row.
- Review the focused queue first, especially class conflicts, cross-class overlaps, mixed/polygon/empty labels, severe quality and background-like boxes. Then have a pathology expert audit a representative, class-stratified sample of the 'Likely usable' set and inspect any disagreed cases. Do not use a suggested rejection or approval to mutate the dataset without a separate correction decision.
- The historical 699-versus-697 strict-count discrepancy remains unresolved as documented in `../review/REVIEW_COUNT_RECONCILIATION.md`. The current run uses the fully inventoried 955-group review package.

## Output files

- `automated_suggestions.csv`: one suggestion per existing review row, separate from human decisions.
- `focused_human_queue.csv`: immediate ambiguous-case rows only; `deferred_review_queue.csv`: recoverability/quarantined-class rows for a later expert phase.
- `group_findings.json`: per-group measurements, source-label details and issue counts.
- `summary.json`: dashboard statistics; `thresholds.json`: configurable rules; `run_quality_screen.py`: reproducible read-only implementation.

**Approval gate:** no original data change, automated acceptance, annotation correction, dataset acquisition or model training occurred. Await approval before any such step.
