"""Repeatable real-checkpoint smoke verification; writes only under reports/verification."""
import sys
import hashlib
import json
from pathlib import Path
import shutil
import time
from unittest.mock import patch

# Prove inference does not depend on outbound connections.
def deny_network(event, args):
    if event == "socket.connect":
        raise RuntimeError("Network connections disabled for offline smoke test")
sys.addaudithook(deny_network)

import config
import numpy as np
import cv2
import size_measurement as size
import onion_pipeline as pipeline
from batch_grading import process_batch

folder = config.REPORT_DIR / "verification"
folder.mkdir(parents=True, exist_ok=True)
weights = [config.SEGMENTATION_MODEL_PATH, config.DEFECT_MODEL_PATH]
before = {str(p.relative_to(config.PROJECT_ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in weights}
records = []
started = time.perf_counter()


def record(name, result):
    pipeline.save_result(result, folder / (name+".json"))
    item = {"check": name, "status": result["status"], "failure": result.get("failure"),
            "onion_count": result.get("onion_count", result.get("total_assessed_onions", 0))}
    records.append(item)
    print(json.dumps(item), flush=True)


images = sorted((config.PROJECT_ROOT / "Onion Segmentation.v7-full.yolov11/test/images").glob("*.jpg"))
seg_model = size.get_model()
def_model = pipeline.get_defect_model()
with patch.object(seg_model, "predict", wraps=seg_model.predict) as seg, patch.object(def_model, "predict", wraps=def_model.predict) as defect:
    original = pipeline.analyze_image(images[0], reference_confirmed=True)
    assert seg.call_count == defect.call_count == 1
record("existing_image", original)

real = process_batch(config.PROJECT_ROOT / "real_images", save=False)
record("real_batch", real)
assert real["total_images"] == 9
assert real["error_images"] == 0
assert real["successful_images"] == 0
assert real["grade_a_percentage"] is None
assert real["failure"]["code"] == "all_images_failed"

blank = folder / "blank.png"
cv2.imwrite(str(blank), np.zeros((640, 640, 3), dtype=np.uint8))
result = pipeline.analyze_image(blank)
record("blank", result)
assert result["failure"]["code"] == "no_segmentation_masks"

missing_ref = next(r for r in real["images"] if r["failure"]["code"] == "reference_missing")
record("missing_reference_real", missing_ref)

# Deterministic sample for a successful model-backed graded report.
successful = None
for index in range(0, len(images), max(1, len(images)//12)):
    result = original if index == 0 else pipeline.analyze_image(images[index], reference_confirmed=True)
    print("CONTROLLED SAMPLE", index, images[index].name, result["status"], flush=True)
    if result["success"]:
        successful = (images[index], result)
        record("successful_image", result)
        break
assert successful is not None, "No assessable controlled sample in deterministic smoke subset"

# Fresh directory keeps previous verification artifacts out of this batch.
mixed_dir = folder / ("mixed_"+successful[1]["report_id"])
mixed_dir.mkdir()
shutil.copy2(successful[0], mixed_dir / "controlled.jpg")
(mixed_dir / "corrupt.jpg").write_bytes(b"invalid image")
mixed = process_batch(mixed_dir, save=False, reference_confirmed=True)
record("mixed_batch", mixed)
assert mixed["status"] == "partial_success"
assert mixed["successful_images"] == 1 and mixed["error_images"] == 1
assert mixed["total_assessed_onions"] == successful[1]["onion_count"]
assert mixed["grade_a_percentage"] == successful[1]["summary"]["grade_a_percentage"]

empty_dir = folder / ("empty_"+successful[1]["report_id"])
empty_dir.mkdir()
empty = process_batch(empty_dir, save=False)
record("empty_batch", empty)
assert empty["failure"]["code"] == "empty_batch"


multi_image = config.PROJECT_ROOT / "Onion Segmentation.v7-full.yolov11/test/images/IMG_E3920_JPG.rf.c633eeb9b622df3da058e48b263ad3c8.jpg"
with patch.object(seg_model, "predict", wraps=seg_model.predict) as seg, patch.object(def_model, "predict", wraps=def_model.predict) as defect:
    multi = pipeline.analyze_image(multi_image, reference_confirmed=True)
    assert seg.call_count == defect.call_count == 1
assert multi["onion_count"] == 3
owned = [d["id"] for o in multi["onions"] for d in o["defects"]]
reviewed = [d["id"] for d in multi["review_defects"]]
assert len(set(owned+reviewed)) == len(owned+reviewed) == multi["defect_detection_count"]
record("multi_onion", multi)

after = {str(p.relative_to(config.PROJECT_ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in weights}
assert before == after
for name in [r["check"] for r in records]:
    json.loads((folder/(name+".json")).read_text(encoding="utf-8"))
    html = (folder/(name+".html")).read_text(encoding="utf-8")
    assert "<!doctype html>" in html and "OnionAI" in html
summary = {"network_connections": "blocked by Python audit hook", "checkpoint_hashes_unchanged": True,
           "checkpoint_sha256": after, "checks": records, "elapsed_seconds": round(time.perf_counter()-started,2),
           "demo_image": str(successful[0].relative_to(config.PROJECT_ROOT))}
(folder/"verification_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print("SMOKE VERIFICATION PASSED", json.dumps(summary), flush=True)
