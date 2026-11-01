"""Pilot selection and decision-isolation checks."""

import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1] / "review"
sys.path.insert(0, str(REVIEW))
import review_dashboard as dashboard


class PilotReviewTests(unittest.TestCase):
    def test_balanced_unique_sample_and_visible_assets(self):
        groups = dashboard.joined_pilot()
        self.assertEqual(len(groups), 20)
        self.assertEqual(len({g["image_id"] for g in groups}), 20)
        self.assertEqual(sum(len(g["rows"]) for g in groups), 24)
        self.assertEqual(Counter(g["primary_class"] for g in groups),
                         {c: 5 for c in ("Botrytis Leaf Blight", "Downy Mildew",
                                         "Purple Blotch", "Stemphylium Leaf Blight")})
        self.assertEqual({g["pilot_category"] for g in groups},
                         {"overlapping boxes", "oversized boxes", "tiny boxes",
                          "conflicting annotations", "poor image quality",
                          "apparently clean box geometry"})
        for group in groups:
            self.assertTrue((dashboard.BATCH / "original" / Path(group["original"]).name).is_file())
            self.assertTrue((dashboard.ROOT / group["annotated"].lstrip("/")).is_file())
            self.assertTrue(all(not row["reviewer_decision"] for row in group["rows"]))

    def test_pilot_decision_never_writes_full_review_csv(self):
        group = dashboard.joined_pilot()[0]
        row = group["rows"][0]
        main_hash = hashlib.sha256(dashboard.CSV_PATH.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            separate = Path(tmp) / "pilot_reviews.csv"
            shutil.copyfile(dashboard.PILOT_CSV, separate)
            with patch.object(dashboard, "PILOT_CSV", separate):
                saved = dashboard.update_focused_decisions({"reviewer": "pilot tester", "changes": [
                    {"queue": row["queue"], "image_id": row["image_id"],
                     "class_id": row["class_id"], "reviewer_decision": "Uncertain",
                     "reviewer_notes": "Needs expert review"}]}, pilot=True)
                self.assertEqual(saved, 1)
                matches = [r for r in dashboard.read_rows(separate)
                           if (r["queue"], r["image_id"], r["class_id"]) ==
                           (row["queue"], row["image_id"], row["class_id"])]
                self.assertEqual(matches[0]["reviewer_decision"], "Uncertain")
                self.assertEqual(matches[0]["reviewer_notes"], "Needs expert review")
            self.assertEqual(hashlib.sha256(dashboard.CSV_PATH.read_bytes()).hexdigest(), main_hash)

    def test_pilot_excludes_other_focused_groups(self):
        outside = next(g for g in dashboard.joined_focused() if g["image_id"] not in dashboard.pilot_ids())
        row = outside["rows"][0]
        with self.assertRaises(ValueError):
            dashboard.update_focused_decisions({"reviewer": "pilot tester", "changes": [
                {"queue": row["queue"], "image_id": row["image_id"],
                 "class_id": row["class_id"], "reviewer_decision": "Approved"}]}, pilot=True)


if __name__ == "__main__":
    unittest.main()
