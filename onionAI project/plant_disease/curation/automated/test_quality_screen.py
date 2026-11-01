import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_quality_screen as screen


class QualityScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.thresholds = json.loads((Path(__file__).parent / "thresholds.json").read_text())

    def test_mixed_label_is_not_silently_converted(self):
        label = b"3 0.5 0.5 0.2 0.2\n3 0.1 0.1 0.2 0.2 0.3 0.3\n"
        result = screen.label_rows(label)
        self.assertEqual(len(result["boxes"]), 1)
        self.assertEqual(result["polygon_rows"], 1)

    def test_duplicate_and_out_of_bounds_are_flagged_not_removed(self):
        frame = np.zeros((500, 500, 3), dtype=np.uint8)
        metrics = screen.image_metrics(frame, self.thresholds)
        boxes = [(3, .50, .50, .2, .2), (3, .50, .50, .2, .2), (3, .99, .50, .2, .2)]
        issues = screen.box_issues(boxes, frame, metrics, self.thresholds)
        self.assertGreaterEqual(issues["near_duplicate_same_class_boxes"], 1)
        self.assertGreaterEqual(issues["out_of_bounds_box"], 1)
        self.assertEqual(len(boxes), 3)

    def test_clear_row_is_only_likely_usable(self):
        row = {"class_id": "3", "queue": "main"}
        finding = {"issues": []}
        result = screen.suggest(row, finding)
        self.assertEqual(result["suggested_decision"], "Likely usable")
        self.assertFalse(result["human_verification_required"])
        self.assertIn("disease identity unverified", result["evidence_level"])

    def test_quarantined_and_mixed_rows_never_auto_approve(self):
        quarantine = screen.suggest({"class_id": "4", "queue": "main"}, {"issues": []})
        mixed = screen.suggest({"class_id": "5", "queue": "mixed-format"}, {"issues": []})
        self.assertEqual(quarantine["human_priority"], "deferred-quarantine")
        self.assertEqual(mixed["suggested_decision"], "Needs correction")
        self.assertTrue(mixed["focused_human_review"])

    def test_generated_inventory_and_human_decisions(self):
        root = Path(__file__).parent
        summary = json.loads((root / "summary.json").read_text())
        with (root / "automated_suggestions.csv").open(encoding="utf-8-sig", newline="") as f:
            suggestions = list(csv.DictReader(f))
        with (root.parent / "review" / "queue_reviews.csv").open(encoding="utf-8-sig", newline="") as f:
            decisions = list(csv.DictReader(f))
        self.assertEqual(summary["processed_unique_groups"], 955)
        self.assertEqual(len(suggestions), len(decisions))
        self.assertEqual(len({r["image_id"] for r in suggestions}), 955)
        self.assertEqual(
            {(r["queue"], r["image_id"], r["class_id"]): r["original_reviewer_decision"] for r in suggestions},
            {(r["queue"], r["image_id"], r["class_id"]): r["reviewer_decision"] for r in decisions},
        )


if __name__ == "__main__":
    unittest.main()
