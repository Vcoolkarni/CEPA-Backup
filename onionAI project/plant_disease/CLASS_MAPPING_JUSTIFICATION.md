# COLD-to-CEPA disease class mapping

The [COLD raw card](https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification) has **single image-level labels**, not pathology-verified CEPA labels or symptom boxes. The table separates an exact ontology-name candidate from an approved training example.

| COLD ID and exact source label | Distinct rows | CEPA four-class mapping | Decision and reason |
| --- | ---: | --- | --- |
| 0 `Iris yellow virus` | 279 | None | Virus is not Botrytis, Downy, Purple or Stemphylium. Retain under its original name outside the four-class positive set. It must not become a negative for all four without reviewing mixed symptoms. |
| 1 `Stemphylium leaf blight and collectrichum leaf blight` | 90 | None | Composite label conflates Stemphylium and Colletotrichum; cannot isolate the Stemphylium cases. Preserve the source spelling in metadata and quarantine for individual expert adjudication. Do not map by substring. |
| 2 `healthy` | 426 | None | Not one of four disease classes. Candidate negative/control only after verifying image suitability and absence of supported symptoms. A source healthy label does not prove absence of every pathogen. |
| 3 `purple blotch` | 18 | `Purple Blotch` **candidate** | Disease name matches CEPA's priority ontology. All 18 survive the tested dedup rule, but image-level diagnosis, capture independence and field applicability still need review before acceptance. No localization boxes exist. |

No COLD class maps to **Botrytis Leaf Blight** or **Downy Mildew**. No COLD class can be confidently promoted to **Stemphylium Leaf Blight**. The [source article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11170091/) discusses several onion diseases, but an article's disease list does not separate the composite image labels. A visually plausible lesion is not sufficient to resolve the pathogen.

The CEPA app/School YOLO archives use explicit IDs 0 Botrytis, 1 Downy, 3 Purple and 5 Stemphylium, but this is a **declared label vocabulary**, not a verified diagnosis. Converting those region labels into image-level presence tags is permissible only after per-image disease identity and annotation completeness have been checked. Preserve original seven-class IDs and the source ZIPs; any four-class training map must be a traceable derivative. Healthy, Rust and Xanthomonas remain quarantined, not silently remapped.

For future multi-label training, represent each approved image with four independent states per class: `present`, `verified_absent`, `unknown`, and a separate `not_applicable/unusable` image status. Do **not** convert `unknown` into `verified_absent`. Mixed-disease images may have several `present` entries. A four-way softmax would wrongly force mutual exclusivity.
