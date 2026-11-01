# CEPA visual annotation review

This directory is a **non-destructive review workspace**. The original `data/source/*.zip` files and all labels inside them are read, never rewritten. No image or annotation is auto-approved. No training or correction has been performed.

## What to open

- Start with [review_sheet.csv](review_sheet.csv). Each row is one visual group × one disease class. `image_id` is the stable key. `review_status` starts `Unreviewed`; `reviewer_decision` starts blank. Valid reviewer decisions are **Approved**, **Needs Correction**, **Rejected**, and **Uncertain**. Put the reason and intended correction in `correction_notes`. Do not edit the original ZIPs.
- Browse [contact_sheets](contact_sheets/) by class. Every tile shows the `image_id`, class-labelled existing boxes, annotation count and number of automated flags. A multi-class visual group appears on multiple class sheets; it counts as **one** original group.
- Open the full-size annotated copy in [annotated](annotated/) when a tile is too small to judge. The images here are rendered *review derivatives*, not replacements for originals.
- [manifest.json](manifest.json) maps each visual group to its source ZIP member paths, copies, original split names and automatic issue flags. [source_metadata.json](source_metadata.json) preserves the ZIPs' README and `data.yaml` text, including publisher attribution and declared licence. [summary.json](summary.json) contains counts and original ZIP SHA-256 hashes.

## Important count discrepancy

`DATASET_AUDIT.md` reports **955 visual groups** and **699 format-valid labelled groups**. This independently implemented reproduction gets the same **955 groups** and **257 SIFT-verified links**, but **697** groups under its strict all-five-field selection. It also finds **14 additional groups** with valid detection rows mixed into non-five-field/polygon labels. To avoid losing either audit candidates or potentially recoverable annotations, the review assets cover the **711-group superset** (697 strict + 14 mixed). The 14 are explicitly flagged `mixed polygon/detection label; not format-clean, review only`. This is *not* a claim that all 711 are usable or that the audit's 699 count was wrong. Reconcile the two-group rule/partition difference before approving a final training manifest. No images were silently dropped to force a count of 699.

All **seven source classes** are visible so reviewers can identify mixed and conflicting labels; Healthy, Rust and Xanthomonas remain **quarantined**, not mapped into the four priority classes. Boxes localize the source annotations, not whole plants or plant counts. Flags such as overlap, dense boxes and low sharpness are review prompts, not automatic error verdicts.

## Reproduce

From `C:\Cepa\onionAI project` in PowerShell:

```powershell
& '.\.venv\Scripts\python.exe' '.\plant_disease\curation\review\generate_review.py'
```

The script requires the two original ZIPs at `plant_disease/data/source/` and Python packages already present in the OnionAI virtual environment (`opencv-python`, `numpy`, `Pillow`). It checks the expected grouping counts before writing assets. A rerun preserves existing `review_status`, `reviewer_decision`, and `correction_notes` for matching `(image_id, disease_class_id)` rows; keep a backup copy of a manually edited CSV before a rerun. It regenerates review derivatives and metadata, not original data. If source ZIP content changes, compare the hashes in `summary.json` before accepting a regenerated result.

## Review procedure

1. Review priority-class sheets first: Botrytis, Downy, Purple Blotch, Stemphylium. Then review the three quarantined classes for class conflicts and source suitability.
2. For each row, inspect the full-size derivative and, when needed, the exact original ZIP image listed in `manifest.json`. Compare every box with the visible symptom, source class and annotation policy in `CURATION_PLAN.md`.
3. Record one of the four decisions in `reviewer_decision`, change `review_status` to `Reviewed` only after an actual human review, and use `correction_notes` for proposed edits. `Needs Correction` is a proposal, not a changed label. `Uncertain` requests expert adjudication.
4. Have a second reviewer or onion-pathology expert adjudicate ambiguous disease classes, conflicting duplicate labels, and questionable symptom boundaries before any derived curated dataset is made.

No annotation correction, dataset acquisition, augmentation, split or training step is authorized by these assets alone.
