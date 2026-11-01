# Four-class coverage after external acquisition

Checked 1 November 2026. Existing CEPA numbers below are provisional structural staging counts from `FINAL_DATASET_REPORT.md`, **not** pathology-approved detections. A single image may occur in more than one class tally. No COLD row has a symptom-region box.

The later binary-only duplicate pass found 812 total COLD groups (rather than 813 under the initial stricter rule). The extra duplicate pair was among Iris-yellow-virus rows, reducing its distinct count from 279 to **278** under the later method. The **18 Purple Blotch candidates and four priority-class coverage table below are unchanged**. This does not make any four-class label expert-approved.

| Priority disease | Existing provisional local groups | Acquired distinct class-named image-level candidates | Newly acquired detection-ready | Main gap |
| --- | ---: | ---: | ---: | --- |
| Botrytis Leaf Blight | 11 | 0 | 0 | No verified open Botrytis set acquired; needs field originals, expert identity and boxes. |
| Downy Mildew | 1 | 0 | 0 | OnionNet advertises the class but export was inaccessible; class count and originals unknown. |
| Purple Blotch | 98 | 18 COLD (256×256 classification images) | 0 | Additional diverse field originals and symptom boxes; avoid counting augmented COLD copies. |
| Stemphylium Leaf Blight | 80 | 0 | 0 | COLD's 90-image combined Stemphylium/**Colletotrichum** label is not separable. Aditya stage-labelled set unverified. |

Separate nonpriority COLD records: 279 distinct Iris-yellow-virus images, 426 healthy images, and 90 mixed Stemphylium/Colletotrichum images. They remain in their source folder and manifest, not mapped into the four priority classes. The 4,502 augmented COLD images were not downloaded or counted.

The acquired COLD set is suitable only as *classification-label candidates* for its original ontology. A classification-first study may be more defensible than forcing YOLO bounding boxes, but this source alone does not cover Botrytis or Downy and cannot establish a clean Stemphylium label. A four-class detector should not be trained until verified original disease identities, symptom-region annotations, split independence, provenance and sufficient class balance are available.
