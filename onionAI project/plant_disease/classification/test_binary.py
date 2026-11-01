"""Focused safeguards for the research-only COLD binary preparation."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from prepare_binary import build
from train_binary import load_rows, metrics


class BinaryPreparationTests(unittest.TestCase):
    def test_duplicates_share_group_and_split(self):
        rows = [
            {"sha256": "a", "original_label_id": "2", "source_revision": "r", "original_path": "a.jpg",
             "extracted_path": "a.jpg", "original_label": "healthy"},
            {"sha256": "a", "original_label_id": "2", "source_revision": "r", "original_path": "a-copy.jpg",
             "extracted_path": "a-copy.jpg", "original_label": "healthy"},
            {"sha256": "b", "original_label_id": "3", "source_revision": "r", "original_path": "b.jpg",
             "extracted_path": "b.jpg", "original_label": "purple blotch"},
        ]
        prepared, summary = build(rows, [])
        self.assertEqual(summary["distinct_groups"], 2)
        self.assertEqual(prepared[0]["duplicate_group"], prepared[1]["duplicate_group"])
        self.assertEqual(prepared[0]["split"], prepared[1]["split"])
        self.assertEqual(prepared[1]["canonical_row"], 0)

    def test_conflicting_duplicate_labels_held(self):
        rows = [
            {"sha256": "same", "original_label_id": "2", "source_revision": "r", "original_path": "a",
             "extracted_path": "a", "original_label": "healthy"},
            {"sha256": "same", "original_label_id": "0", "source_revision": "r", "original_path": "b",
             "extracted_path": "b", "original_label": "Iris yellow virus"},
        ]
        prepared, summary = build(rows, [])
        self.assertEqual(summary["held_conflict_groups"], 1)
        self.assertTrue(all(row["split"] == "hold" for row in prepared))

    def test_unknown_source_label_is_rejected(self):
        rows = [{"sha256": "x", "original_label_id": "9", "source_revision": "r",
                 "original_path": "x", "extracted_path": "x", "original_label": "new disease"}]
        with self.assertRaisesRegex(ValueError, "Unrecognized COLD source label"):
            build(rows, [])

    def test_loader_rejects_group_leakage(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "manifest.csv"
            fields = ["verification_status", "duplicate_group", "split", "binary_label", "row_index", "canonical_row"]
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows([
                    {"verification_status": "source_documented_binary_candidate", "duplicate_group": "g",
                     "split": "train", "binary_label": "healthy", "row_index": 0, "canonical_row": 0},
                    {"verification_status": "source_documented_binary_candidate", "duplicate_group": "g",
                     "split": "test", "binary_label": "healthy", "row_index": 1, "canonical_row": 0},
                ])
            with self.assertRaisesRegex(ValueError, "Duplicate leakage"):
                load_rows(path)

    def test_metrics_match_confusion(self):
        result = metrics([0, 0, 1, 1], [0, 1, 1, 1])
        self.assertEqual(result["confusion_matrix_true_rows_pred_cols"], [[1, 1], [0, 2]])
        self.assertAlmostEqual(result["accuracy"], 0.75)


if __name__ == "__main__":
    unittest.main()
