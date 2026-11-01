# CEPA onion-plant disease dataset curation plan (approval required)

Prepared 31 October 2026. This is a plan, not a curated dataset or a training run. [DATASET_AUDIT.md](DATASET_AUDIT.md) is the numerical source of truth. The two source ZIPs remain untouched. Public sources below are *candidates*, not acquired or counted. Their publisher-stated licences and upstream photograph rights need checking before use.

## 1. Baseline and acceptance target

- 2,411 ZIP image entries collapse to **955 distinct visual groups** under the audit's source-ID plus pHash/SIFT method. School's 504 source IDs occur in app; its augmented entries are not independent images.
- **699 groups** have at least one decodable, nonempty, syntactically valid five-field YOLO detection label. This is a *format-valid upper bound*, not 699 expert-approved images. The other 256 groups are unresolved, not automatically healthy or unusable.
- Target: at least **1,500 independently sourced, deduplicated, image-quality-approved, fully reviewed original images with policy-consistent annotations**. The arithmetic minimum is **801 additional approved originals** if all 699 pass; every rejected or priority-ineligible current group adds one to the acquisition requirement. The 955-group count is not proof of 955 separate camera captures.
- No one should claim the target is reached from public dataset headline totals, augmented copies, repeated frames, or the present 699 format-valid count.

### Class-wise current coverage

These are image groups containing a clean positive box for the class (not exclusive categories; an image may appear in several rows, and conflicting-label groups are still included). The additional box counts come from this pass's read-only scan of 844 clean-positive **app entries**; they are preliminary annotation-instance counts, **not** counts for the exact 699 deduplicated groups and not quality-approved boxes. Before curation, export a group-level manifest and compute both image-group and validated-box counts after adjudication.

| Existing ID | Label | App entries with class, all valid lines (audit) | School export entries with class (augmented) | Deduplicated clean positive groups | Clean app-entry boxes (this pass) | Decision |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Botrytis Leaf Blight | 72 | 180 | **70** | 1,629 | Priority; severely underrepresented |
| 1 | Downy Mildew | 72 | 180 | **54** | 1,120 | Priority; most underrepresented |
| 2 | Healthy | 140 | 358 | 131 | 1,204 | Quarantine; no automatic healthy/negative interpretation |
| 3 | Purple Blotch | 294 | 180 | **225** | 1,214 | Priority; largest supported pool, still modest |
| 4 | Rust | 72 | 180 | 69 | 1,867 | Quarantine pending pathology/rights review |
| 5 | Stemphylium Leaf Blight | 211 | 180 | **170** | 968 | Priority; needs more coverage |
| 6 | Xanthomonas Leaf Blight | 72 | 180 | 60 | 1,067 | Quarantine; class conflicts require adjudication |

The four priority rows overlap; their sum is **not** a count of distinct priority-eligible groups. Recompute that union after review. Do not silently map any of the three quarantined labels into the four priority classes or treat their images as negatives. Keep the original ID/name map and source label files traceable. Any eventual four-class training ID map is a separate, explicit, approved derivative with a reversible mapping table.

## 2. Review of the 699 format-valid groups

The prior audit screened every ZIP label and clustered images; this planning pass also scanned all **844 clean-positive app entries** as a read-only annotation-flag check. Entry-level figures below overlap and are *triage flags*, not confirmed errors or counts of 699 unique groups. The School annotations can be used to compare the same source, not to increase original-image totals.

| Review queue | Evidence | Required decision |
| --- | --- | --- |
| Conflicting duplicate labels | **25** clean near-duplicate groups have different class sets. `XBlight_70_jpg` and `XBlight_75_jpg` explicitly differ between class 5 and 6 copies. | Expert adjudication from original image, disease evidence and provenance; never majority-vote by filename. |
| Box target/extent consistency | Prior audit found same-class IoU >0.5 in **222 app entries**, >0.8 in **26**. Read-only scan confirms **26** >0.8 among 844 clean-positive app entries. It also flagged **87** entries with >=25 boxes, including `BBlight_3` with 124. | Inspect whether boxes are duplicate lesions, distinct adjacent spots, nested leaf-versus-lesion targets, or legitimate multi-lesion annotation. Remove/reshape only after review. |
| Mixed classes | **73** of 844 clean-positive app entries contain boxes of >1 class. | Check every label independently. Mixed disease is allowed when genuinely visible; quarantine uncertain diagnoses. |
| Broad boxes | Read-only scan found 170 app box instances across classes covering >50% of image area (class counts: 23/22/18/26/56/19/6 for IDs 0–6). | Check against symptom-region policy; broad diseased zone may be valid, whole-leaf/plant boxes are not automatically valid lesion boxes. |
| Rounded coordinate overflow | Prior audit found **425** app box edges up to 0.0000603 outside [0,1]. | Clip only in a derived curated label after visual QA; retain original coordinates/source. |
| Image suitability | Prior audit: **295** app entries with short side <224 px, **26** with aspect >4:1; watermark, very narrow crops, bulb-only/irrelevant and synthetic artifacts noted in samples. | Review focus, resolution, actual onion foliage, field realism, symptom visibility and annotation legibility. Do not reject solely from a heuristic. |
| Missing/mixed format outside the 699 | **220** empty app labels (some visibly diseased); **87** app images contain **121** polygon-like non-five-field lines. | Review as possible new valid candidates. Reannotate polygons to a consistent target if approved. Never treat empty as confirmed negative by default. |
| Existing leakage | **235** duplicate clusters span existing splits, **227** with clean positives. | Ignore both exports' supplied train/valid/test assignments when making a combined split. |

Suggested first-pass review order: (1) 25 class-conflict groups, (2) priority-class images with high-overlap/dense/broad boxes, (3) low-resolution or extreme-crop candidates, (4) all other 699 groups, (5) empty/polygon groups that might be recoverable. Review **all 699** visually and at box level before accepting them, even if no heuristic flags fire. Record `accepted`, `corrected`, `quarantined`, or `rejected` for each visual group; preserve reviewer, reason, original label, proposed label and pathology sign-off. A second reviewer adjudicates class disagreements and a random QA sample. Do not confuse automatic anomaly detection with diagnosis.

## 3. Additional dataset research and the 801-image gap

**No external source has yet contributed a verified independent image to the count.** Version headline sizes can include augmentation, subsets copied from other projects, unsuitable classes, or classification-only imagery. For each candidate, inspect raw originals, class ontology, box meaning, capture provenance, licence/attribution and visual overlap with both current ZIPs before calculating a usable yield.

| Candidate and source | What is available | Compatibility / decision |
| --- | --- | --- |
| [OnionNet disease model 2](https://universe.roboflow.com/onionnet/onionnet_disease_model-2-hdkxc) | Publisher page lists **1,485 project images**, object detection; classes include Downy Mildew and Purple Blotch plus Healthy/Burn Tip; CC BY 4.0 declared. A model-version total of 3,275 is **not** a raw-original count. | Highest-priority public screening for Downy and Purple. Obtain source/version manifest and inspect raw-vs-augmented count, lesion-vs-leaf boxes, duplication with current sources and rights. Do not count 1,485 automatically. |
| [Aditya stemphylium/purple blotch](https://universe.roboflow.com/aditya-rias5/onion_stemphylium_purple_blotch) | **448 project images**, object detection, four initial/mid-stage labels; CC BY 4.0 declared. | Potential Purple/Stemphylium contribution only after expert confirmation that stage labels can be reduced to the corresponding disease *without losing diagnostic meaning*. Check overlap with Aditya's [238-image project](https://universe.roboflow.com/aditya-rias5/onion_disease_detection) and current ZIPs. Neither count is yet an independent-original yield. |
| [TOM2024](https://data.mendeley.com/datasets/3d4yg89rtr/1) | 25,844 raw images across **tomato, onion and maize**, plus 12,227 cropped/labeled images across many conditions; CC BY 4.0 stated. | Screen onion-only raw field photos and exact disease names first. Its labels are image/category oriented, not verified symptom boxes; any compatible originals would need fresh box annotation. Do not use the cross-crop headline count as onion yield. |
| [COLD onion leaf classification](https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification) | 815 raw classification images; Purple Blotch **18**, Stemphylium-*and*-Colletotrichum composite **90**, other labels outside target; CC BY 4.0 stated. | Small possible Purple source after dedup and new symptom boxes. **Do not** map composite blight to Stemphylium. Augmented 4,502-image version does not add originals. |
| [YOLO-ODD study](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2025.1551794/full) | Study reports **1,000 captured originals**, 200 each for four diseases including Purple/Stemphylium, plus 200 healthy; boxes used. | Potentially useful only if authors release images/labels and licence permits use. Other two disease categories do not map to target. Verify provenance and avoid counting study totals as accessible data. |
| [Other Roboflow republications](https://universe.roboflow.com/skripsi-lqyrv/onion-disease-2) | Example: 844-image project with the same seven names; publisher says CC BY 4.0. | High duplicate risk relative to current ZIPs; treat primarily as possible annotation cross-check until hash/visual/source audit proves independent captures. |

An onion-specific, box-compatible public source with substantial **Botrytis** coverage was **not verified** in this research. Some public “downy mildew” sets concern grapes/other crops or different pathogens; they are not onion positives. Therefore, plan a **new field collection** rather than banking on public totals: collect at least 801 *additional accepted* originals, with deliberate extra capacity for QA rejection and duplicates. Provisional acquisition priorities: Botrytis and Downy first, then Stemphylium and Purple; aim for varied farms, dates, devices, lighting, plant growth stages, severity and multi-leaf/field scenes. Set per-class numeric quotas only after the 699-group acceptance/priority-union recount and public-source screening. Count by capture original, not by crop, resize, rotation, augmentation or lesion box.

For each accepted external image retain creator/publisher, URL/DOI, version, licence text, attribution wording, original filename/ID, download date, SHA-256, any parent/derivative ID, capture/session/site if available, class and annotation provenance, reviewer and usage decision. A CC BY 4.0 notice on a redistribution project is not proof it owns every upstream photograph; resolve uncertainty before commercial/demo reuse.

## 4. Proposed annotation policy: *symptom-region detection*

1. **Task unit:** a box localizes a visible disease-symptom region on onion foliage, not an entire onion plant. Multi-leaf/multi-plant images may contain many symptom boxes. Do not infer plant count, diseased-plant count, or whole-plant localization from these labels.
2. **Allowed positive diagnoses (provisional):** IDs 0 Botrytis Leaf Blight, 1 Downy Mildew, 3 Purple Blotch, 5 Stemphylium Leaf Blight. Confirm visually with a qualified onion-pathology reviewer; appearance alone may not disambiguate diseases. Use `uncertain/review` outside training when diagnosis is ambiguous. Keep Healthy, Rust and Xanthomonas quarantined; no implicit remapping.
3. **Extent:** draw the tightest axis-aligned box around each visually contiguous, diagnostically relevant symptom patch. Separate spatially distinct patches; one coalesced continuous patch may receive one box. Do not use a full leaf/plant box to cover tiny lesions. Avoid duplicate nested boxes around the same target. Document an explicit minimum legibility threshold in pixels after a sample-based reviewer calibration; do not silently discard small symptoms.
4. **Completeness:** annotate all visible, class-confirmed supported symptom regions in each retained image, including multiple classes if genuinely present. Mark occluded/blurred/uncertain regions for review, not a confident disease label. Do not label unrelated mechanical damage or generic yellowing as a named disease.
5. **Negative/suitability semantics:** an empty label file is a training negative only after a reviewer confirms a suitable onion-foliage image with no visible *supported* symptom. “No supported detection” is not “healthy” and not absence of every disease. Bulb-only, irrelevant crop, extreme blur or unusable images are excluded or held in suitability QA, not negatives.
6. **Format and QA:** use YOLO five-field detection boxes (`class_id x_center y_center width height`, normalized); validate finite values, positive area, coordinates within [0,1], matching image, and visual fit. Keep polygons separately if ever needed; no automatic polygon conversion without review. Preserve source label and an edit log for every derived correction.
7. **Review protocol:** two-pass annotation on class-conflict and ambiguous images, pathology expert adjudication, periodic inter-annotator comparison, and a frozen written example sheet for tight lesions, coalesced lesions, broad blight and mixed disease. Record confidence of diagnosis as review metadata, not an invented model ground truth.

If CEPA later needs actual *plant* boxes and plant counts, collect or annotate a **separate plant-instance layer** with explicit plant boundaries/IDs; do not repurpose these symptom boxes.

## 5. Leakage-safe split strategy

1. Build a provenance manifest before splitting. Group by actual capture session/field plot/plant/date and shared original ID where known; union with SHA-256, source-name and audited pHash/SIFT duplicate links. All crops, rotations, resized exports and augmented derivatives of an original remain in one group. If source/capture linkage is uncertain, conservatively group or exclude from held-out test.
2. Reserve an **external test set** collected at unseen site/date (ideally different device/collector) before model selection; aim for about **15%** of approved originals, enough class-positive groups for each of four diseases. Allocate the remainder to train/validation at approximately **70/15/15 overall**, adjusting only to meet real group-level class representation. No image from a test capture session enters train/validation.
3. Use group-aware, multi-label stratification, because images may have several diseases. Check both per-class **image groups** and **box instances**; the rare Botrytis/Downy classes drive collection and split feasibility. Do not fix a split if a class lacks enough independent capture groups to assess it; collect more first.
4. Ignore the current ZIP split assignments: 235 visual groups cross splits already. Any augmentation is done **after** assigning groups and is train-only. School augmented variants never appear as independent validation/test observations.
5. Freeze a manifest with `group_id`, source/capture lineage, class labels, split, hashes, reviewer status and licence. Re-run exact, perceptual and local-feature overlap checks between final splits; manually inspect suspicious cross-split pairs and report unresolved provenance. Publish counts by originals/groups, disease and site, not export-entry totals.

## 6. Proposed work order and approval gate

1. Approve the four-class provisional scope and symptom-region policy, including the quarantine treatment of Healthy/Rust/Xanthomonas.
2. Create a **derived** read-only-source manifest for the 955 groups, then visually review the 699 clean-positive groups and the 256 unresolved groups; record acceptance and exact priority-class union. Preserve both ZIPs and source labels.
3. Screen public candidates with original/augmentation, ontology, rights and overlap checks. Report *verified accepted* yield by class; collect the remaining gap as new field captures with provenance.
4. Annotate/review to the policy, split by capture group/site/date, run leakage and box QA, then report whether 1,500 accepted unique originals are reached. **Only then** request separate approval for training.

**Approval requested:** this document proposes decisions; it does not apply labels, move or delete images, change the existing OnionAI pipeline, or train a model.
