"""Guarded local inference for the COLD binary research checkpoint.

Field scenes and CEPA's four named disease outputs are deliberately unsupported.
This module is not wired into the production OnionAI bulb worker or backend.
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image, ImageOps
from torch import nn
from torchvision import models, transforms


CHECKPOINT = Path(__file__).resolve().parent / "runs" / "cold_binary_research_v1" / "best_binary_research_calibrated.pt"
FOUR_DISEASES = ["Botrytis Leaf Blight", "Downy Mildew", "Purple Blotch", "Stemphylium Leaf Blight"]
PREPROCESS = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


@lru_cache(maxsize=2)
def load_model(checkpoint_path: str):
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint.get("task") != "research_binary_source_label_status" or "calibration" not in checkpoint:
        raise ValueError("Unsupported or uncalibrated checkpoint")
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint


def assess_quality(image: Image.Image) -> list[str]:
    flags = []
    if min(image.size) < 224:
        flags.append("low_resolution")
    rgb = np.asarray(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if float(gray.mean()) < 30 or float(gray.mean()) > 225:
        flags.append("extreme_illumination")
    if float(gray.std()) < 12:
        flags.append("very_low_contrast")
    if float(cv2.Laplacian(gray, cv2.CV_64F).var()) < 20:
        flags.append("severe_blur_proxy")
    return flags


def analyze_image(image_path: str | Path, *, scene_type: str, checkpoint_path: str | Path = CHECKPOINT) -> dict:
    """Return a structured research result, abstaining outside close-leaf scope."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    flags = assess_quality(image)
    base = {
        "model": "cold_binary_research_v1",
        "model_scope": "source-labelled healthy versus diseased, close onion leaf only",
        "scene_type": scene_type,
        "image_width": image.width,
        "image_height": image.height,
        "quality_flags": flags,
        "disease_predictions": [],
        "unsupported_priority_classes": FOUR_DISEASES,
        "plant_count": None,
        "symptom_regions": [],
    }
    if scene_type != "close_leaf":
        return {**base, "status": "not_assessable", "reason": "Multi-plant/field scenes are outside the validated COLD close-leaf task."}
    if flags:
        return {**base, "status": "not_assessable", "reason": "Image quality requires review before this research model can assess it."}
    checkpoint_path = Path(checkpoint_path)
    if not checkpoint_path.is_file():
        return {**base, "status": "model_unavailable", "reason": "Research checkpoint is missing."}
    model, checkpoint = load_model(str(checkpoint_path.resolve()))
    with torch.no_grad():
        logits = model(PREPROCESS(image).unsqueeze(0))[0]
    calibration = checkpoint["calibration"]
    probs = torch.softmax(logits / float(calibration["temperature"]), dim=0).tolist()
    index = int(np.argmax(probs))
    predicted = checkpoint["labels"][index]
    confidence = float(probs[index])
    status = "research_prediction" if confidence >= float(calibration["abstain_below"]) else "uncertain"
    return {
        **base, "status": status,
        "binary_label": predicted if status == "research_prediction" else None,
        "internal_validation_scaled_scores": {label: float(value) for label, value in zip(checkpoint["labels"], probs)},
        "confidence": confidence,
        "confidence_scope": "temperature-scaled on COLD internal validation only; not externally calibrated",
        "reason": "Research-only COLD label prediction; not a CEPA disease diagnosis." if status == "research_prediction"
                  else "Score falls below the internal validation abstention threshold.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Research-only COLD binary close-leaf inference")
    parser.add_argument("image", type=Path)
    parser.add_argument("--scene-type", required=True, choices=["close_leaf", "field"])
    args = parser.parse_args()
    print(json.dumps(analyze_image(args.image, scene_type=args.scene_type), indent=2))


if __name__ == "__main__":
    main()
