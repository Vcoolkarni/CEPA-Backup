# Dataset provenance and transfer

The old laptop has original bulb training ZIPs, extracted YOLO datasets,
plant-disease app/School source ZIPs, acquired COLD raw data, and extensive
curation manifests. Exact major archive hashes are in
`migration/MODEL_AND_ARCHIVE_HASHES.md`; every local path and size is in the
private `migration/LOCAL_INVENTORY.csv`.

`onionAI project/plant_disease/curation/external/SOURCE_LICENSE_REGISTER.md`
records declared terms and unresolved upstream photo rights. Its companion
`ACQUISITION_MANIFEST.csv` and `UNIQUE_IMAGE_RECONCILIATION.md` record
acquisition/deduplication evidence. The autonomous `FINAL_DATASET_REPORT.md`
states the staged four-class set is **not training-ready**. Do not publish
unclear-rights images, infer rights from an article's open-access license, or
count augmented/near-duplicate files as independent originals.

Git intentionally excludes datasets and personal images. Privately transfer
authorized original ZIPs, extracted data and curation manifests if research
must continue; verify hashes and keep source attribution alongside each
archive. If a source is reacquired, use only its verified official source and
re-run deduplication before merging. No source labels are changed here.
