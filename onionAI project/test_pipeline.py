"""Offline regression tests. Model predictions are mocked; geometry and grading are real."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
import cv2

import config
import onion_pipeline as pipeline
import size_measurement as size
from batch_grading import process_batch
from quality_engine import classify_onion
from reporting import save_reports, render_html


class Tensor:
    def __init__(self, data):
        self.data = np.array(data)
    def cpu(self):
        return self
    def numpy(self):
        return self.data


class Boxes:
    def __init__(self, boxes, classes):
        self.xyxy = Tensor(boxes)
        self.cls = Tensor(classes)
        self.conf = Tensor([0.95]*len(classes))
    def __len__(self):
        return len(self.cls.data)


def prediction(classes=(1, 0, 2)):
    boxes, masks = [], []
    for i, cls in enumerate(classes):
        x = 10+80*i
        mask = np.zeros((320, 320), dtype=np.uint8)
        mask[20:70, x:x+50] = 1
        masks.append(mask)
        boxes.append([x, 20, x+50, 70])
    return SimpleNamespace(masks=SimpleNamespace(data=Tensor(masks)) if masks else None,
                           boxes=Boxes(boxes, classes), names=config.SEGMENTATION_CLASSES)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.image = self.root/"onions.png"
        cv2.imwrite(str(self.image), np.zeros((320, 320, 3), dtype=np.uint8))
    def tearDown(self):
        self.temp.cleanup()

    def assess(self, pred=None, defects=None):
        with patch.object(size, "get_model") as seg, patch.object(pipeline, "detect_defects", return_value=defects or []) as det:
            seg.return_value.predict.return_value = [pred or prediction()]
            result = pipeline.analyze_image(self.image, reference_confirmed=True)
            self.assertEqual(seg.return_value.predict.call_count, 1)
            self.assertEqual(det.call_count, 1)
            return result

    def test_single_pass_multi_onion_json(self):
        result = self.assess()
        self.assertTrue(result["success"])
        self.assertEqual(result["onion_count"], 2)
        self.assertEqual(result["summary"]["grade_a_percentage"], 100)
        self.assertEqual([o["diameter_mm"] for o in result["onions"]], [50, 50])
        self.assertEqual([o["type"] for o in result["onions"]], ["Red-Onion", "Yellow-Onion"])
        json.dumps(result, allow_nan=False)

    def test_grading_boundaries(self):
        for diameter, expected in [(44.99, "URS"), (45, "Grade A"), (65, "Grade A"), (65.01, "URS")]:
            self.assertEqual(classify_onion(diameter, False, False, False).grade, expected)
        for flags in [(True, False, False), (False, True, False), (False, False, True)]:
            self.assertEqual(classify_onion(50, *flags).grade, "URS")
        for diameter in [None, float("nan"), float("inf"), -1]:
            with self.assertRaises(ValueError):
                classify_onion(diameter, False, False, False)

    def test_missing_reference_completes_without_size_or_grade(self):
        result = self.assess(prediction((0, 2)))
        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed_without_size")
        self.assertIsNone(result["failure"])
        self.assertFalse(result["reference_confirmed"])
        self.assertTrue(all(onion["diameter_mm"] is None for onion in result["onions"]))
        self.assertTrue(all(onion["size_status"] == "unavailable_unverified" for onion in result["onions"]))
        self.assertTrue(all(onion["grade"] is None for onion in result["onions"]))
        self.assertIsNone(result["summary"]["grade_a_percentage"])

    def test_no_masks_and_reference_only(self):
        for pred, code in [(prediction(()), "no_segmentation_masks"), (prediction((1,)), "no_onions")]:
            self.assertEqual(self.assess(pred)["failure"]["code"], code)

    def test_empty_onion_mask_does_not_shift_matches(self):
        pred = prediction()
        pred.masks.data.data[1] = 0
        self.assertEqual(self.assess(pred)["failure"]["code"], "invalid_onion_mask")

    def test_invalid_and_corrupt_image(self):
        with patch.object(size, "get_model") as model:
            self.assertEqual(pipeline.analyze_image(self.root/"missing.png")["failure"]["code"], "invalid_image_path")
            bad = self.root/"bad.jpg"
            bad.write_bytes(b"not an image")
            self.assertEqual(pipeline.analyze_image(bad)["failure"]["code"], "corrupt_image")
            model.assert_not_called()

    def test_inference_exception(self):
        with patch.object(size, "get_model", side_effect=RuntimeError("test failure")), patch.object(pipeline, "detect_defects", return_value=[]):
            result = pipeline.analyze_image(self.image)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["failure"]["code"], "inference_exception")

    def test_best_match_and_ambiguity(self):
        onions = [{"id": 1, "box": [0,0,100,100]}, {"id": 2, "box": [100,0,200,100]}]
        defects = [{"id": 1, "class": "rotten", "confidence": .9, "box": [20,20,40,40]},
                   {"id": 2, "class": "sprout", "confidence": .8, "box": [90,30,110,60]},
                   {"id": 3, "class": "double_split", "confidence": .7, "box": [500,500,510,510]}]
        assigned, review = pipeline.associate_defects(onions, defects)
        self.assertEqual(len(assigned[1]), 1)
        self.assertEqual(len(assigned[2]), 0)
        self.assertEqual([r["reason"] for r in review], ["ambiguous", "unassigned"])
        self.assertEqual(sum(map(len, assigned.values()))+len(review), len(defects))
        self.assertEqual(assigned[1][0]["confidence"], .9)

    def test_normal_association_remains_overlap_based(self):
        onions = [{"id": 1, "box": [0, 0, 100, 100]}]
        defects = [{"id": 1, "class": "rotten", "confidence": .9, "box": [20, 20, 40, 40]}]
        assigned, review = pipeline.associate_defects(onions, defects)
        self.assertEqual(review, [])
        self.assertEqual(len(assigned[1]), 1)
        self.assertIsNotNone(assigned[1][0]["association_score"])
        self.assertNotIn("association_method", assigned[1][0])

    def test_nearest_fallback_associates_single_plausible_onion(self):
        onions = [{"id": 1, "box": [100, 100, 200, 200]}]
        defects = [{"id": 1, "class": "rotten", "confidence": .9, "box": [30, 130, 50, 150]}]
        assigned, review = pipeline.associate_defects(onions, defects)
        self.assertEqual(review, [])
        self.assertEqual(len(assigned[1]), 1)
        self.assertEqual(assigned[1][0]["association_method"], "nearest_fallback")
        self.assertIsNone(assigned[1][0]["association_score"])
        self.assertGreater(assigned[1][0]["distance_ratio"], config.MAX_DEFECT_DISTANCE_RATIO)
        self.assertLessEqual(assigned[1][0]["distance_ratio"], 1.25)

    def test_nearest_fallback_keeps_equally_plausible_onions_in_review(self):
        onions = [
            {"id": 1, "box": [100, 100, 200, 200]},
            {"id": 2, "box": [110, 100, 210, 200]},
        ]
        defects = [{"id": 1, "class": "rotten", "confidence": .9, "box": [30, 130, 50, 150]}]
        assigned, review = pipeline.associate_defects(onions, defects)
        self.assertEqual(assigned, {1: [], 2: []})
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["reason"], "ambiguous")
        self.assertEqual(len(review[0]["candidates"]), 2)

    def test_no_defects_remain_empty(self):
        assigned, review = pipeline.associate_defects(
            [{"id": 1, "box": [0, 0, 100, 100]}], []
        )
        self.assertEqual(assigned, {1: []})
        self.assertEqual(review, [])
    def test_unresolved_withholds_grades(self):
        result = self.assess(defects=[{"id": 1, "class": "rotten", "confidence": .8, "box": [500,500,510,510]}])
        self.assertEqual(result["status"], "not_assessable")
        self.assertTrue(result["review_required"])
        self.assertTrue(all(o["grade"] is None for o in result["onions"]))
        self.assertEqual(result["summary"]["assessed_onion_count"], 0)

    def test_normal_onion_filtered(self):
        pred = SimpleNamespace(boxes=Boxes([[0,0,10,10]]*4, [0,1,2,3]), names=config.DEFECT_CLASSES)
        with patch.object(pipeline, "get_defect_model") as model:
            model.return_value.predict.return_value = [pred]
            defects = pipeline.detect_defects(np.zeros((32,32,3), dtype=np.uint8))
        self.assertEqual({d["class"] for d in defects}, set(config.SUPPORTED_DEFECTS))
        self.assertEqual(len(defects), 3)

    def test_mixed_batch_contract_and_weighting(self):
        valid = self.assess()
        (self.root/"bad.jpg").write_bytes(b"bad")
        invalid = pipeline.analyze_image(self.root/"bad.jpg")
        with patch("batch_grading.analyze_image", side_effect=lambda p, **kwargs: invalid if Path(p).name == "bad.jpg" else valid):
            batch = process_batch(self.root, save=False)
        self.assertEqual(batch["status"], "partial_success")
        self.assertEqual(batch["total_images"], 2)
        self.assertEqual(batch["failed_images"], 1)
        self.assertEqual(batch["total_assessed_onions"], 2)
        self.assertEqual(batch["grade_a_percentage"], 100)
        self.assertEqual(batch["grade_a_count"], 2)

    def test_invalid_empty_all_failed_batches(self):
        self.assertEqual(process_batch(self.root/"missing", save=False)["failure"]["code"], "invalid_folder")
        empty = self.root/"empty"
        empty.mkdir()
        self.assertEqual(process_batch(empty, save=False)["failure"]["code"], "empty_batch")
        invalid = pipeline.analyze_image(self.root/"missing")
        with patch("batch_grading.analyze_image", return_value=invalid):
            result = process_batch(self.root, save=False)
        self.assertEqual(result["failure"]["code"], "all_images_failed")
        self.assertIsNone(result["grade_a_percentage"])

    def test_batch_catches_exception_and_bad_contract(self):
        for response in [RuntimeError("test"), {"success": True, "onion_count": 1}]:
            with patch("batch_grading.analyze_image", **({"side_effect": response} if isinstance(response, Exception) else {"return_value": response})):
                result = process_batch(self.root, save=False)
            self.assertEqual(result["error_images"], 1)

    def test_html_and_json(self):
        result = self.assess()
        result["image_name"] = '<script>alert("x")</script>'
        paths = save_reports(result, self.root/"out"/"report.json")
        self.assertEqual(json.loads(Path(paths["json"]).read_text(encoding="utf-8")), json.loads(json.dumps(result)))
        html = Path(paths["html"]).read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn('<script>alert', html)
        self.assertIn("100.00%", html)
        invalid = pipeline.analyze_image(self.root/"missing")
        self.assertIn("Not assessed", render_html(invalid))


    def test_unconfirmed_reference_completes_and_preserves_defects(self):
        defect = {"id": 1, "class": "rotten", "confidence": .9, "box": [100, 30, 110, 40]}
        with patch.object(size, "get_model") as seg, patch.object(
            pipeline,
            "detect_defects",
            return_value=[defect],
        ):
            seg.return_value.predict.return_value = [prediction((1, 0))]
            result = pipeline.analyze_image(self.image)
        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed_without_size")
        self.assertIsNone(result["failure"])
        self.assertFalse(result["reference_confirmed"])
        self.assertIsNone(result["onions"][0]["diameter_mm"])
        self.assertEqual(result["onions"][0]["size_status"], "unavailable_unverified")
        self.assertIsNone(result["onions"][0]["grade"])
        self.assertTrue(result["onions"][0]["rotten"])
        self.assertEqual(result["summary"]["defect_counts"]["rotten"], 1)
        self.assertIsNone(result["summary"]["grade_a_percentage"])

    def test_weighted_batch_percentages(self):
        from copy import deepcopy
        good = self.assess()
        bad = deepcopy(good)
        bad["onion_count"] = bad["summary"]["assessed_onion_count"] = 1
        bad["summary"].update(grade_a_count=0, urs_count=1, grade_a_percentage=0, urs_percentage=100)
        (self.root/"second.jpg").write_bytes(b"mock image")
        with patch("batch_grading.analyze_image", side_effect=[good, bad]):
            result = process_batch(self.root, save=False, reference_confirmed=True)
        self.assertEqual(result["total_assessed_onions"], 3)
        self.assertEqual(result["grade_a_percentage"], 66.67)
        self.assertEqual(result["urs_percentage"], 33.33)
        paths = save_reports(result, self.root/"batch.json")
        self.assertIn("66.67%", Path(paths["html"]).read_text(encoding="utf-8"))

    def test_api_upload_and_health(self):
        import threading
        import urllib.request
        import urllib.error
        from http.server import HTTPServer
        from local_api import Handler
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(url+"/health", timeout=5) as response:
                self.assertEqual(json.load(response)["status"], "ready")
            valid = self.assess()
            with patch("local_api.analyze_image", return_value=valid) as analyze, patch("local_api.save_result"):
                request = urllib.request.Request(url+"/analyze", data=self.image.read_bytes(),
                            headers={"Content-Type": "image/png", "X-OnionAI-Reference-Confirmed": "true"})
                with urllib.request.urlopen(request, timeout=5) as response:
                    self.assertTrue(json.load(response)["success"])
                self.assertTrue(analyze.call_args.kwargs["reference_confirmed"])
            with self.assertRaises(urllib.error.HTTPError) as context:
                urllib.request.urlopen(urllib.request.Request(url+"/analyze", data=b""), timeout=5)
            self.assertEqual(context.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()

