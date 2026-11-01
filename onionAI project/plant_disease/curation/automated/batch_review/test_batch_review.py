"""Focused batch-review decision safety tests; no source images are changed."""

import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

REVIEW = Path(__file__).resolve().parents[2] / "review"
sys.path.insert(0, str(REVIEW))
import review_dashboard as dashboard


class BatchReviewTests(unittest.TestCase):
    def test_source_queue_counts_and_manual_decisions_not_inferred(self):
        groups = dashboard.joined_focused()
        self.assertEqual(len(groups), 156)
        self.assertEqual(sum(len(g["rows"]) for g in groups), 182)
        self.assertTrue(all(g["original"].startswith("/batch_original/") for g in groups))
        self.assertTrue(all(g["annotated"].startswith("/") for g in groups))
        for group in groups:
            for row in group["rows"]:
                if not row["reviewer_decision"]:
                    self.assertNotEqual(row["reviewer_decision"], row["suggested_decision"])

    def test_batch_save_preserves_other_decisions_and_rejects_duplicate_keys(self):
        groups = dashboard.joined_focused()
        group = next(g for g in groups if len(g["rows"]) > 1)
        chosen = group["rows"][0]
        other = group["rows"][1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path = root / "queue_reviews.csv"
            rows = []
            for src, decision in ((chosen, ""), (other, "Approved")):
                rows.append({field: "" for field in dashboard.FIELDS} |
                            {"queue": src["queue"], "image_id": src["image_id"],
                             "class_id": src["class_id"], "reviewer_decision": decision,
                             "reviewer": "prior reviewer" if decision else ""})
            with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, dashboard.FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            change = {"queue": chosen["queue"], "image_id": chosen["image_id"],
                      "class_id": chosen["class_id"], "reviewer_decision": "Needs Correction",
                      "reviewer_notes": "Check the box", "correction_requirements": "Tighten annotation"}
            with patch.object(dashboard, "ROOT", root), patch.object(dashboard, "CSV_PATH", csv_path):
                self.assertEqual(dashboard.update_focused_decisions(
                    {"reviewer": "human", "changes": [change]}), 1)
                saved = dashboard.read_rows()
                self.assertEqual(saved[0]["reviewer_decision"], "Needs Correction")
                self.assertEqual(saved[1]["reviewer_decision"], "Approved")
                self.assertEqual(saved[1]["reviewer"], "prior reviewer")
                with self.assertRaises(ValueError):
                    dashboard.update_focused_decisions(
                        {"reviewer": "human", "changes": [change, change]})

    def test_no_automated_suggestion_as_decision(self):
        group = dashboard.joined_focused()[0]
        row = group["rows"][0]
        with self.assertRaises(ValueError):
            dashboard.update_focused_decisions({"reviewer": "human", "changes": [
                {"queue": row["queue"], "image_id": row["image_id"],
                 "class_id": row["class_id"], "reviewer_decision": row["suggested_decision"]}]})


if __name__ == "__main__":
    unittest.main()
