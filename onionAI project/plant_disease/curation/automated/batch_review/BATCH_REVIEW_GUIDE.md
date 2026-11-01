# CEPA focused batch review

This package covers **156 unique image groups and 182 image/class review rows** from `focused_human_queue.csv`. Each image appears once in the batch interface; if it has several class rows, decide each class independently. The original pane is an exact byte copy from the source ZIP, and the second pane is the existing annotated review derivative. Neither source labels nor source images are edited.

## Fastest workflow

1. From `C:\Cepa\onionAI project`, run `.\.venv\Scripts\python.exe plant_disease\curation\review\review_dashboard.py` and open [the focused batch review](http://127.0.0.1:8765/batch_review.html).
2. Enter your reviewer name. Start with **critical** severity, then **high**, then **moderate**. Filter by disease class when a class-specific expert is available. Healthy, Rust and Xanthomonas stay quarantined; a review decision does not release them for training.
3. Compare the exact original with the box overlay. Read each warning and its explanation. These are quality heuristics, **not validated disease diagnoses**. Overlapping boxes may be legitimate. Use `Uncertain` when disease identity or annotation intent cannot be established.
4. Give one explicit decision for each image/class row you have examined. Enter notes for ambiguity and correction requirements for `Needs Correction`. Use **Save changed decisions**. Only changed rows are submitted; pre-existing decisions remain intact.
5. Use **Next needing review** to skip complete groups. The progress strip shows complete/partial image groups and reviewed class rows separately. Export the current [review summary CSV](http://127.0.0.1:8765/api/batch-export) whenever needed.

Decisions persist in the existing `plant_disease/curation/review/queue_reviews.csv`. The export includes human decisions alongside, but separate from, automated suggestions. Reloading the page restores saved decisions. The reviewer name alone is stored in browser local storage; decisions and notes are stored server-side.

## Reproducing the package

Run `.\.venv\Scripts\python.exe plant_disease\curation\automated\batch_review\prepare_batch_review.py` from the OnionAI root. The script checks exact 156/182 focused counts and unique image/class keys, reads source ZIPs and `group_findings.json`, and verifies any existing copies match the ZIP bytes. It never writes into the source datasets or the manual decision CSV. Outputs are `original/` and `manifest.json` under this directory.

No annotation corrections, dataset acquisition, class remapping, model training, or automatic human approvals are performed by this workflow. Wait for explicit approval before using decisions to apply corrections or train.
