# Model register

| Model | Active role | Local path | Status |
| --- | --- | --- | --- |
| Onion segmentation | Onion/reference regions | `onionAI project/runs/segmentation/onion_size_v1/weights/best.pt` | Required for bulb pipeline |
| YOLOv8n four-class | onion, rotten, sprout, double_split | `onionAI project/runs/detect/runs/sih_v2/yolov8n_4class_balanced/weights/best.pt` | Required for bulb pipeline |
| EfficientNet-B0 binary | COLD source-label research | `onionAI project/plant_disease/classification/runs/cold_binary_research_v1/` | Experimental; not app-integrated |

The folder contains other historical run/epoch checkpoints. The active
paths are defined in source, not inferred from filenames. Preserve all
historical files in a private transfer if continued research requires them.
Verify active hashes in `migration/MODEL_AND_ARCHIVE_HASHES.md`. No model was
retrained or altered for this migration. Training-data/image rights require
review before publishing any checkpoint through Git LFS.
