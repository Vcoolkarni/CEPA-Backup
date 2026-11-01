# Leakage-safe classification dataset plan

This is a **design**, not a generated training set or split. Source ZIPs, COLD parquet/JPEG bytes, labels, existing models and application code remain unchanged.

## 1. Evidence and review gates

1. Use the pinned COLD raw shard and CEPA app v1 **source-image representatives** as separate inputs. Treat School v1 as annotation cross-reference and augmentation lineage, not extra originals. Exclude COLD's augmented subset. Record source URL/revision/licence, capture ID if known, original filename, SHA-256, decoded-pixel hash, perceptual-match group, dimensions and image-level label evidence.
2. Have qualified onion-disease reviewers adjudicate each proposed positive at **image level**. For CEPA detection images, do not infer image-level absence from an empty or incomplete box file. Resolve the 25 conflicting duplicate groups and any mixed-disease frames. Keep uncertain diagnoses as `unknown` and quarantine nonpriority identities; do not majority-vote labels or force COLD's composite class.
3. Define intended input: close leaf, whole plant or multi-plant field scene. COLD is mainly 256-pixel close leaves, whereas CEPA's deployment goal includes multiple plants. Record scene type and capture context. Require enough verified field scenes to test the intended use; a close-leaf result must not be advertised as multi-plant competence.
4. Create a **derived** flat manifest, one original capture/visual group per row, with four tri-state disease tags (`present`, `verified_absent`, `unknown`), reviewer/provenance fields, quality status and a split group. Preserve source labels separately. If multilabel loss is used, mask unknown targets so they do not contribute as negatives. Keep unusable/ambiguous samples outside the supervised train/evaluation pools.

## 2. Grouping and split

Group by actual site/plot, plant and capture session where available; union with original image ID, School/app lineage, SHA-256, decoded-pixel hash and reviewed perceptual/SIFT duplicate links. All crops/resizes/augments from one original stay in one group. If site/session identity is missing, treat that as a split-risk field and conservatively group linked files or exclude them from the final test set. Recheck the COLD↔CEPA pairs with stronger crop/rotation matching before combining; the previous strict check found zero, not a proof of independence.

Reserve a **site/date/device-held-out external test collection first** (about 15–20% of independently approved originals, conditional on sufficient per-class positives). Then allocate the rest approximately 70–75% training and 10–15% validation at the **group** level. Balance by multi-label class presence and scene/source strata without breaking groups. [scikit-learn's group splitters](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html) prevent a group from appearing in both sides of a split; ordinary stratified splitting alone does not. Multi-label, multi-site allocation will need an explicit deterministic group-level algorithm and audits rather than assuming single-label `StratifiedGroupKFold` solves all constraints. Freeze a split seed and immutable manifest. Apply any augmentation only to training groups, after splitting.

Before training, assert: no exact/verified-near group crosses splits; no capture session/site leak into the external test; all rows decode; every positive has diagnosis evidence; unknown targets are masked; per-class positive and reviewed-negative counts exist in validation and test; counts are by original group, not transformed files. Report unresolved probable duplicates rather than hiding them.

## 3. Evaluation and integration contract

Measure per-class sensitivity, precision, F1 and precision–recall performance with confidence intervals on the frozen test, plus false-positive behaviour on healthy/other-disease/hard-negative images. Choose per-class decision thresholds and an abstention rule **using validation only**. Report performance separately for close-leaf and multi-plant field scenes, and by source/site. Check probability calibration and shift from COLD's 256-pixel imagery to phone field photos. Do not report accuracy alone in this imbalanced, multi-label task.

An eventual plant worker result should state image-level disease candidates, calibrated score/uncertainty, model and dataset version, and `not_assessable` when quality or distribution is unsupported. It must **not** emit boxes, plant counts or affected-plant IDs from the classifier. Keep this contract separate from the existing bulb worker, grading and Firebase/Gas flow. Any backend/Flutter integration is a later, separately approved task.
