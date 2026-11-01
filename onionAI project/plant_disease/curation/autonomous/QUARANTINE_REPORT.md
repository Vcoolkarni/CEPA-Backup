# CEPA plant-disease quarantine

767 groups were not structurally staged. The 188 staged groups are **also held from training** pending identity, annotation-completeness, provenance and rights verification.

| Source queue | Quarantined groups |
| --- | ---: |
| main | 509 |
| mixed-format | 14 |
| recoverability | 244 |

No image was automatically declared unusable solely from blur, size, overlap or lighting proxies. Automated REJECT rows: 0.

The 244 recoverability groups comprise 183 empty-only and 61 polygon-only groups in the existing queue summary. Empty does not mean healthy; polygon rows were not converted. Both require annotation adjudication before training use.

See FINAL_DATASET_MANIFEST.csv for every group, source copy, flags and disposition. No source sample was deleted.

## Expert-dependent issues

- Resolve conflicting disease labels among source copies; no majority vote or silent remap.
- Review every mixed/polygon-only and empty label before converting or treating it as a negative.
- Adjudicate nested/broad/tiny boxes and completeness of all visible symptom regions.
- Verify Healthy, Rust and Xanthomonas independently; they are not four-class positives.
- Verify publisher licence and upstream photograph rights and collect capture/session provenance.
- Review quality-proxy flags visually; blur and background heuristics alone do not justify rejection.
