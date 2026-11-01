"""Guardrails for the separate, research-only COLD binary classifier."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from inference import CHECKPOINT, analyze_image, load_model


class InferenceGuardrailTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "leaf.png"
        rng = np.random.default_rng(7)
        Image.fromarray(rng.integers(35, 215, size=(256, 256, 3), dtype=np.uint8)).save(self.path)

    def test_field_scene_abstains_before_loading_model(self):
        result = analyze_image(self.path, scene_type="field", checkpoint_path="missing.pt")
        self.assertEqual(result["status"], "not_assessable")
        self.assertEqual(result["disease_predictions"], [])
        self.assertIsNone(result["plant_count"])
        self.assertEqual(result["symptom_regions"], [])

    def test_low_quality_abstains(self):
        Image.new("RGB", (100, 100), "black").save(self.path)
        result = analyze_image(self.path, scene_type="close_leaf", checkpoint_path="missing.pt")
        self.assertEqual(result["status"], "not_assessable")
        self.assertIn("low_resolution", result["quality_flags"])

    def test_missing_model_is_explicit(self):
        result = analyze_image(self.path, scene_type="close_leaf", checkpoint_path="missing.pt")
        self.assertEqual(result["status"], "model_unavailable")
        self.assertNotIn("binary_label", result)

    def test_real_checkpoint_never_claims_four_class_or_localization(self):
        self.assertTrue(CHECKPOINT.is_file())
        result = analyze_image(self.path, scene_type="close_leaf")
        self.assertIn(result["status"], {"research_prediction", "uncertain"})
        self.assertEqual(result["disease_predictions"], [])
        self.assertEqual(len(result["unsupported_priority_classes"]), 4)
        self.assertIsNone(result["plant_count"])
        self.assertEqual(result["symptom_regions"], [])
        self.assertEqual(set(result["internal_validation_scaled_scores"]), {"healthy", "source_labelled_diseased"})
        model_a, _ = load_model(str(CHECKPOINT.resolve()))
        model_b, _ = load_model(str(CHECKPOINT.resolve()))
        self.assertIs(model_a, model_b)


if __name__ == "__main__":
    unittest.main()
