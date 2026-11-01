"""Post-hoc internal validation calibration for the COLD binary experiment.

This does not validate field generalization or the four CEPA disease classes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import models

from train_binary import HERE, ImageRows, load_rows


def nll(logits: np.ndarray, targets: np.ndarray, temperature: float) -> float:
    scaled = logits / temperature
    shifted = scaled - scaled.max(axis=1, keepdims=True)
    logsumexp = np.log(np.exp(shifted).sum(axis=1))
    return float(np.mean(logsumexp - shifted[np.arange(len(targets)), targets]))


def calibrate(checkpoint_path: Path, manifest_path: Path, output_path: Path) -> dict:
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    rows = [r for r in load_rows(manifest_path) if r["split"] == "val"]
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    loader = DataLoader(ImageRows(rows, train=False), batch_size=32, shuffle=False, num_workers=0)
    logits, targets = [], []
    with torch.no_grad():
        for images, labels, _ in loader:
            logits.append(model(images).numpy())
            targets.append(labels.numpy())
    scores = np.concatenate(logits)
    labels = np.concatenate(targets)
    temperatures = np.arange(0.5, 5.01, 0.05)
    temperature = float(min(temperatures, key=lambda value: nll(scores, labels, float(value))))
    scaled = scores / temperature
    probabilities = np.exp(scaled - scaled.max(axis=1, keepdims=True))
    probabilities /= probabilities.sum(axis=1, keepdims=True)
    confidences = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == labels
    candidate_thresholds = np.arange(0.5, 0.991, 0.01)
    feasible = [float(t) for t in candidate_thresholds if (confidences >= t).sum() >= len(labels) // 2
                and float(correct[confidences >= t].mean()) >= 0.90]
    threshold = min(feasible) if feasible else 1.0
    accepted = confidences >= threshold
    info = {
        "temperature": temperature,
        "abstain_below": threshold,
        "validation_nll_before": nll(scores, labels, 1.0),
        "validation_nll_after": nll(scores, labels, temperature),
        "validation_accepted": int(accepted.sum()),
        "validation_total": len(labels),
        "validation_accepted_accuracy": float(correct[accepted].mean()) if accepted.any() else None,
        "scope": "COLD internal validation only; no field or four-disease calibration",
    }
    checkpoint["calibration"] = info
    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, output_path)
    (output_path.parent / "calibration.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    run = HERE / "runs" / "cold_binary_research_v1"
    parser.add_argument("--checkpoint", type=Path, default=run / "best_binary_research.pt")
    parser.add_argument("--manifest", type=Path, default=HERE / "derived" / "binary_manifest.csv")
    parser.add_argument("--output", type=Path, default=run / "best_binary_research_calibrated.pt")
    args = parser.parse_args()
    print(json.dumps(calibrate(args.checkpoint, args.manifest, args.output), indent=2))
