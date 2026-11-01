"""Safety and reproducibility tests for non-destructive CEPA curation."""

import csv
import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_dataset as prep
import validate_dataset as valid


class AutonomousCurationTests(unittest.TestCase):
    def test_source_zip_hashes_unchanged(self):
        expected = json.loads((prep.REVIEW / "summary.json").read_text(encoding="utf-8"))["source_zip_sha256"]
        for path in (prep.APP, prep.SCHOOL):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected[path.name])

    def test_decisions_are_separate_and_not_human_approvals(self):
        rows = prep.read_csv(HERE / "CURATION_DECISIONS.csv")
        self.assertEqual(len(rows), 1035)
        self.assertEqual(len({(r["queue"], r["image_id"], r["class_id"]) for r in rows}), 1035)
        self.assertEqual(Counter(r["automated_decision"] for r in rows),
                         {"NEEDS_EXPERT_REVIEW": 845, "KEEP": 180, "CORRECT": 10})
        self.assertTrue(all(r["training_eligible"] == "false" and r["disease_identity"] == "UNVERIFIED"
                            for r in rows))
        main = prep.read_csv(prep.REVIEW / "queue_reviews.csv")
        self.assertEqual(Counter(r["reviewer_decision"] for r in main), {"": 1034, "Approved": 1})

    def test_pilot_visual_rows_are_complete_and_distinct_from_human_csv(self):
        rows = prep.read_csv(HERE / "pilot_automated_assessment.csv")
        pilot = prep.read_csv(prep.AUTOMATED / "pilot_review" / "pilot_reviews.csv")
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({r["image_id"] for r in rows}), 20)
        self.assertTrue(all(r["pilot_visual_review"] == "true" for r in rows))
        self.assertTrue(all(not r["reviewer_decision"] for r in pilot))

    def test_minor_clip_preserves_class_and_bounds(self):
        boxes = [(3, 0.5, 0.5, 1.00004, 0.4)]
        clipped, changed = prep.corrected_label(boxes)
        self.assertTrue(changed)
        self.assertEqual(clipped[0][0], 3)
        self.assertGreaterEqual(clipped[0][1]-clipped[0][3]/2, 0)
        self.assertLessEqual(clipped[0][1]+clipped[0][3]/2, 1)
        with self.assertRaises(ValueError):
            prep.corrected_label([(3, 0.5, 0.5, 1.1, 0.4)])

    def test_manifest_and_validation_gate(self):
        manifest = prep.read_csv(HERE / "FINAL_DATASET_MANIFEST.csv")
        self.assertEqual(len(manifest), 955)
        self.assertEqual(len({m["image_id"] for m in manifest}), 955)
        self.assertEqual(Counter(m["automated_group_status"] for m in manifest),
                         {"QUARANTINED": 767, "PROVISIONAL_STRUCTURE_CANDIDATE": 188})
        self.assertEqual(len(prep.read_csv(HERE / "quarantine" / "manifest.csv")), 767)
        self.assertEqual(len(list((HERE / "quarantine" / "images").iterdir())), 767)
        self.assertEqual(sum(bool(m["derived_label_path"]) for m in manifest), 75)
        self.assertTrue(all(m["training_eligible"] == "false" for m in manifest))
        checked = valid.validate()
        self.assertEqual(checked["status"], "STRUCTURAL_CHECKS_PASSED")
        self.assertFalse(checked["training_ready"])
        self.assertEqual(checked["cross_split_sift_verified_pairs"], [])


if __name__ == "__main__":
    unittest.main()
