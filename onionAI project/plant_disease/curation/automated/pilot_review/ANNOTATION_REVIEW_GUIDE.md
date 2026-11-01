# CEPA onion-plant disease annotation pilot

This 20-image pilot follows the **symptom-region detection** policy in `plant_disease/CURATION_PLAN.md`. A detection box is not a whole-plant box and must not be used to infer plant count. The four priority classes are Botrytis Leaf Blight, Downy Mildew, Purple Blotch and Stemphylium Leaf Blight. Their identities still require a qualified onion-pathology reviewer; automated flags are triage aids, not diagnoses. Healthy, Rust and Xanthomonas remain quarantined.

## A good symptom-region box

- It tightly surrounds a visible, contiguous, diagnostically relevant symptom patch on onion foliage, with minimal surrounding background or unaffected leaf.
- It covers the visible extent of that patch without clipping the symptom or extending beyond the image.
- Spatially separate patches have separate boxes. One continuous coalesced patch may have one box.
- It is legible enough for a reviewer to inspect. A tiny box is a warning, not an automatic reason to delete a symptom; record whether the region can actually be verified.
- The class is supported by the visible evidence and, where needed, expert diagnosis. Generic yellowing, mechanical injury, or a bulb-only region must not be assigned a named foliar disease without evidence.

## Overlap: legitimate versus correction

Overlapping boxes can be legitimate when **distinct visible symptom patches overlap in the image**, when a patch is partly occluded, or when two genuinely different supported symptom types coexist. Keep both only if each box has its own identifiable target. Do **not** remove a box solely because an overlap heuristic fired.

Mark **Needs Correction** when two boxes duplicate the same target without justification, a broad full-leaf/plant box hides small localized patches, a box includes mostly background, a box is materially misaligned, a class ID is wrong, a box is out of bounds, or a visible supported symptom was omitted. In correction requirements, identify the box/region and the intended edit; this pilot does not apply the edit.

## Reject versus uncertain

Use **Rejected** for an unusable *image example*: irrelevant crop or bulb-only content for this foliar task, unresolvable blur/occlusion, a synthetic or severely altered image inappropriate for the intended field task, or an image whose annotation cannot be recovered. Record the reason. Do not reject based on a single low-resolution, blur, lighting, or overlap proxy without inspecting the original.

Use **Uncertain** when the image is potentially useful but disease identity cannot be established confidently, the symptom could be another disease or non-disease damage, source copies conflict, a polygon/detection mixture needs specialist adjudication, or box intent is unclear. State what evidence or expert review would resolve it. Do not silently remap a class. **Approved** means the reviewer has checked image suitability, class identity and every relevant box for that image/class combination—not just that automated checks passed.

An empty label is **not** automatically healthy or a training negative. A suitable negative would require manual confirmation that no supported symptom is visible. This pilot does not create negatives.

## Fast pilot workflow

1. Start the local dashboard with `.\.venv\Scripts\python.exe plant_disease\curation\review\review_dashboard.py` from `C:\Cepa\onionAI project`, then open [the pilot page](http://127.0.0.1:8765/pilot_review.html).
2. Review the original on the left and annotated derivative on the right. Read the pilot category and every automated warning. Categories identify sampling reasons, not verdicts. The two “apparently clean box geometry” cases have **no automated geometry flags** but may still have image-quality flags; they are not pre-approved controls.
3. For each class row in the image, choose Approved, Needs Correction, Rejected or Uncertain. Enter concise notes; for Needs Correction, specify the intended box/label correction. If an image has multiple class rows, review each independently and save once.
4. Use **Save changed decisions**. Decisions are written only to this pilot's `pilot_reviews.csv`, not the 156-group queue's `queue_reviews.csv`. Reload to verify persistence. Export the [pilot summary CSV](http://127.0.0.1:8765/api/pilot-export) after reviewing all 20 groups.
5. Summarize recurring causes: duplicate or broad boxes, tiny unverifiable regions, class disagreements, poor image quality, and unclear disease identity. Count decisions by class and pilot category. Use those findings to adjust the **review instructions and triage priorities** for the full 156-group queue; do not change thresholds, original annotations, mappings, or dataset membership without separate approval.

The 20 groups are five per priority class and span overlapping boxes, oversized boxes, tiny boxes, conflicting annotations, poor image quality and apparently clean box geometry. There are **24 image/class decision rows** because some images have more than one class. Source attribution remains visible in the dashboard. No image is automatically approved or corrected.
