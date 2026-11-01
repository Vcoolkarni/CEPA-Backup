# Unique-image reconciliation

**1 November 2026 addendum (binary research preparation):** A broader pHash candidate search (Hamming distance ≤16) followed by SIFT feature matching and RANSAC geometry confirmed one additional near-duplicate pair, COLD rows 596 and 799. The three verified pairs are 562/789, 596/799 and 627/652. Therefore the later binary research manifest conservatively groups the 815 COLD rows into **812 groups**, not 813. This does not change the older strict-rule audit below; it supersedes its distinct-group count for the binary research experiment. The combined local-plus-COLD broad grouping is at most 955 + 812 = **1,767** before any capture-session or disease-label verification. See `../../classification/derived/binary_summary.json` and `../../classification/prepare_binary.py`.

Run 1 November 2026 with `verify_cold.py`. The [per-image acquisition manifest](ACQUISITION_MANIFEST.csv) records every raw COLD row and match. Source ZIPs were read, not altered.

| Population | Rows / groups | Exact or strict near duplicates found | Distinct under tested method |
| --- | ---: | ---: | ---: |
| Existing CEPA local visual-group representatives | 955 | Already grouped in prior audit | 955 visual groups, **not** verified independent captures |
| COLD/AgML pinned raw parquet | 815 | 2 identical rows, both Iris yellow virus; 0 strict near pairs beyond these | 813 |
| COLD versus CEPA representatives | 815 compared against 955 | 0 byte/pixel exact; 0 strict near | 813 not matched to local representatives |
| Combined broad visual groups | 1,770 input rows/groups | 2 COLD repeats | **1,768** under tested rule; **not** a four-class usable count |

The COLD repeated rows are indexes 652 = 627 and 789 = 562. COLD class counts after those exact repeats: Iris yellow virus 279, combined Stemphylium/Colletotrichum 90, healthy 426, Purple Blotch 18. Only the last 18 are unambiguously named for one CEPA priority class; all are image-level labels and **zero are detection-ready**.

Method: SHA-256 of original JPEG bytes, SHA-256 of EXIF-transposed RGB pixels, then 64-bit DCT perceptual hash within Hamming distance 5 plus aspect-ratio tolerance 0.08 and normalized 64×64 grayscale mean-squared error at most 400. CEPA comparison used the 955 original ZIP members named in `FINAL_DATASET_MANIFEST.csv`; COLD used all 815 bytes from the pinned parquet. This deliberately conservative near-match rule can miss crops, rotations, strong lighting changes, resized/retouched derivatives or same capture session. Thus zero cross-source matches is **not proof** of capture independence. Full-resolution Mendeley originals and Roboflow exports were unavailable, so their overlap remains unknown.

Target accounting: **0 newly acquired detection-ready four-class examples**, and the prior project has **0 expert-confirmed training-usable examples**. The evidence-backed shortfall to 1,500 confirmed usable originals remains **1,500**. Even an optimistic tally of all 955 existing visual groups plus 18 distinct COLD Purple candidates reaches only 973 potentially relevant groups, at least **527 below target** before excluding nonpriority, weak, unboxed or mislabelled images. This optimistic figure is not a validated usable count.
