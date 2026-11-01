# CEPA manual annotation review dashboard

The three queues are prepared from the original ZIPs without changing their images or labels:

| Queue | Distinct visual groups | Meaning |
| --- | ---: | --- |
| 1 — Main | 697 | At least one nonempty source label file has only valid five-field YOLO detection rows. Syntax-valid does **not** mean visually approved. |
| 2 — Mixed format | 14 | Detection rows coexist with polygon-style rows. The dashboard shows the existing detection boxes; no polygon is converted or discarded. |
| 3 — Recoverability | 244 | Empty-only or polygon-only labels. Polygon outlines are shown in amber where coordinates permit; they are **not** detection boxes or approved examples. |

The combined queues account for **955 visual groups**. The recoverability queue has 183 empty-only and 61 polygon-only visual groups (different unit from the 194/64 source-ID counts in `REVIEW_COUNT_RECONCILIATION.md`). Existing 711 annotated images and 36 sheets remain untouched; the new queue adds 244 annotated review derivatives and 12 contact sheets under `recoverability/`.

## Start the dashboard

From PowerShell:

```powershell
cd 'C:\Cepa\onionAI project'
& '.\.venv\Scripts\python.exe' '.\plant_disease\curation\review\review_dashboard.py'
```

Open <http://127.0.0.1:8765/> on **this laptop**. The server binds only to localhost and serves generated review images, not the original ZIP contents. Stop it with `Ctrl+C` in that terminal. No packages or internet connection are required.

The reproducible queue-asset command is:

```powershell
& '.\.venv\Scripts\python.exe' '.\plant_disease\curation\review\prepare_review_queues.py'
```

It checks the expected 955/697/14/244 grouping and preserves existing human decision fields in `queue_reviews.csv` on rerun. Make a backup of a manually edited decision CSV before regeneration.

## How to complete a review

1. Select Queue 1, 2, or 3. Filter by disease class/hint, status, or image/source ID. The left list and class-wise progress table update live. Multi-class images have **one row per class**; their multiple rows still represent one original visual group.
2. Inspect the large annotated preview. Use **Open full image** for details and **Open contact sheet** for nearby examples. The source IDs, original source attribution, declared licence and automated issue flags appear beneath the image. The exact ZIP member paths are in `manifest.json` (Queues 1–2) or `recoverability_manifest.json` (Queue 3).
3. Choose **Approved**, **Needs Correction**, **Rejected**, or **Uncertain**; enter your reviewer name and notes. Describe any required annotation edits in **Correction requirements**. Click **Save review decision**. Only that explicit human action changes the row to `Reviewed`; no image is auto-approved. Use **Next unreviewed** to continue.
4. Queue 2 requires explicit review of both annotation formats. Do not treat the rendered five-field boxes as complete merely because polygon rows are not drawn on the older Queue 2 previews. Open the source label member via the manifest for adjudication. Queue 3 may be marked `Needs Correction` or `Uncertain` when relabeling could recover it; it is **not** a clean detection example simply because it was reviewed.
5. Healthy, Rust and Xanthomonas remain **quarantined**. The dashboard flags these classes; a reviewer decision records visual assessment, **not** authorization to train on or remap them. Disease-class disputes should be escalated to an onion-pathology reviewer.

The dashboard saves individual row decisions in **`queue_reviews.csv`** with reviewer, notes, correction requirements and UTC review time. It does not write to the original `review_sheet.csv`, either ZIP, or any source annotation. The class-wise progress table counts reviewed rows and decisions per class; it does not claim training approval or 1,500 usable originals. Export/backup `queue_reviews.csv` to share progress. A second reviewer can examine the same rows, but the current CSV stores one latest decision per row; preserve a backup before intentionally replacing another reviewer's entry.

## Automated quality triage

The dashboard now also shows the separate automated suggestions from `../automated/automated_suggestions.csv`: processed-group totals, suggested-category counts, class-wise quality counts, detected issues and reasons. Filter by **Automated suggestion** or check **Immediate human-review queue only**. The current focused queue is a triage shortlist, not a biological ground-truth verdict. Recoverability and quarantined classes remain deferred, not approved. A human decision you save remains separate from the automated suggestion—even when they disagree.

To rerun the read-only screen after deliberately changing `../automated/thresholds.json`:

```powershell
& '.\.venv\Scripts\python.exe' '.\plant_disease\curation\automated\run_quality_screen.py'
```

Then reload the dashboard tab. See `../automated/AUTOMATED_CURATION_REPORT.md` for measured counts, thresholds and limitations. No validated disease classifier was used; “Likely usable” refers only to configured structural/quality checks. Expert sampling and final pathology review remain necessary before any dataset is considered training-ready.

The historical audit's 699-versus-697 strict-count discrepancy remains documented in `REVIEW_COUNT_RECONCILIATION.md`. Do not force two groups into Main to make the counts match; the three queues are a conservative, fully inventoried workflow pending final acceptance accounting.

**Approval gate:** this dashboard supports visual decisions only. Do not apply correction notes to source labels, acquire new datasets, create training splits, or train a model without a separate approval.
