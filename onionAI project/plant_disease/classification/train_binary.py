"""Research-only EfficientNet-B0 COLD healthy/diseased baseline.

No checkpoint from this script is approved for CEPA's four-disease field mode.
The test split is source-group disjoint, but source metadata cannot establish a
different capture site/session, so external field generalization is untested.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms


PLANT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "derived" / "binary_manifest.csv"
LABELS = ["healthy", "source_labelled_diseased"]


def load_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("Empty binary manifest")
    groups = {}
    for row in rows:
        if row["verification_status"] != "source_documented_binary_candidate":
            continue
        group = row["duplicate_group"]
        split = row["split"]
        if group in groups and groups[group] != split:
            raise ValueError(f"Duplicate leakage: {group}")
        groups[group] = split
    canonical = [row for row in rows if row["verification_status"] == "source_documented_binary_candidate"
                 and row["row_index"] == row["canonical_row"]]
    if set(row["split"] for row in canonical) != {"train", "val", "test"}:
        raise ValueError("A required split is missing")
    for split in ("train", "val", "test"):
        if set(row["binary_label"] for row in canonical if row["split"] == split) != set(LABELS):
            raise ValueError(f"Both binary labels required in {split}")
    return canonical


class ImageRows(Dataset):
    def __init__(self, rows: list[dict], train: bool):
        self.rows = rows
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            *([transforms.RandomHorizontalFlip(), transforms.ColorJitter(brightness=0.12, contrast=0.12)] if train else []),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int):
        row = self.rows[index]
        with Image.open(PLANT / row["image_path"]) as image:
            tensor = self.transform(image.convert("RGB"))
        return tensor, LABELS.index(row["binary_label"]), row["row_index"]


def metrics(y_true: list[int], y_pred: list[int]) -> dict:
    cm = [[0, 0], [0, 0]]
    for truth, pred in zip(y_true, y_pred):
        cm[truth][pred] += 1
    by_class = {}
    for index, name in enumerate(LABELS):
        tp = cm[index][index]
        fp = cm[1 - index][index]
        fn = cm[index][1 - index]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        by_class[name] = {"support": sum(cm[index]), "precision": precision, "recall": recall, "f1": f1}
    return {
        "confusion_matrix_true_rows_pred_cols": cm,
        "accuracy": sum(cm[i][i] for i in range(2)) / max(1, len(y_true)),
        "macro_f1": sum(v["f1"] for v in by_class.values()) / 2,
        "per_class": by_class,
    }


@torch.no_grad()
def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[dict, list[dict]]:
    model.eval()
    truth, pred, records = [], [], []
    for images, labels, row_ids in loader:
        logits = model(images.to(device)).cpu()
        predictions = logits.argmax(dim=1).tolist()
        for t, p, rid, logit in zip(labels.tolist(), predictions, row_ids, logits.tolist()):
            truth.append(t)
            pred.append(p)
            records.append({"row_index": rid, "true": LABELS[t], "predicted": LABELS[p], "logits": logit})
    return metrics(truth, pred), records


def train(args: argparse.Namespace) -> dict:
    if args.epochs < 1:
        raise ValueError("epochs must be >= 1")
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    rows = load_rows(args.manifest)
    split_rows = {split: [r for r in rows if r["split"] == split] for split in ("train", "val", "test")}
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    loaders = {
        split: DataLoader(ImageRows(records, split == "train"), batch_size=args.batch_size,
                          shuffle=split == "train", num_workers=0, pin_memory=device.type == "cuda")
        for split, records in split_rows.items()
    }
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    for parameter in model.features.parameters():
        parameter.requires_grad = False
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
    model.to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=0.001, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    args.output.mkdir(parents=True, exist_ok=True)
    best_score = -1.0
    best_epoch = 0
    history = []
    patience = 0
    for epoch in range(1, args.epochs + 1):
        if epoch == 4:
            for parameter in model.features[-2:].parameters():
                parameter.requires_grad = True
            optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=0.0001, weight_decay=0.01)
        model.train()
        total_loss = 0.0
        count = 0
        for images, labels, _ in loaders["train"]:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
                logits = model(images)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            total_loss += float(loss.item()) * len(labels)
            count += len(labels)
        val_metrics, _ = evaluate(model, loaders["val"], device)
        entry = {"epoch": epoch, "train_loss": total_loss / count, "val_macro_f1": val_metrics["macro_f1"],
                 "val_accuracy": val_metrics["accuracy"]}
        history.append(entry)
        print(json.dumps(entry), flush=True)
        if val_metrics["macro_f1"] > best_score + 1e-4:
            best_score, best_epoch, patience = val_metrics["macro_f1"], epoch, 0
            torch.save({
                "state_dict": model.state_dict(), "labels": LABELS, "epoch": epoch,
                "source": "COLD/AgML raw", "task": "research_binary_source_label_status",
                "manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
                "preprocessing": "full-frame resize 224x224; ImageNet mean/std",
                "approval": "research_only_not_cepa_four_class_or_field_validated",
            }, args.output / "best_binary_research.pt")
        else:
            patience += 1
            if patience >= 3:
                break

    checkpoint = torch.load(args.output / "best_binary_research.pt", map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["state_dict"])
    val_metrics, _ = evaluate(model, loaders["val"], device)
    test_metrics, test_records = evaluate(model, loaders["test"], device)
    failures = [r for r in test_records if r["true"] != r["predicted"]]
    result = {
        "task": "research_binary_source_label_status",
        "model": "EfficientNet-B0 ImageNet transfer learning",
        "device": str(device), "best_epoch": best_epoch, "seed": args.seed,
        "split_counts": {split: dict(Counter(r["binary_label"] for r in records)) for split, records in split_rows.items()},
        "validation": val_metrics, "internal_heldout_test": test_metrics,
        "failure_rows": failures[:25], "failure_count": len(failures), "history": history,
        "limitations": [
            "COLD source labels are not CEPA-adjudicated four-disease diagnoses.",
            "This split is duplicate-group disjoint but lacks separate-site capture provenance.",
            "COLD images are 256x256 close leaf views; multi-plant field generalization is untested.",
            "Raw softmax outputs are not calibrated probabilities; do not deploy this checkpoint.",
        ],
    }
    (args.output / "evaluation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--output", type=Path, default=HERE / "runs" / "cold_binary_research_v1")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=20261101)
    args = parser.parse_args()
    result = train(args)
    print(json.dumps({"best_epoch": result["best_epoch"], "validation": result["validation"],
                      "internal_heldout_test": result["internal_heldout_test"]}, indent=2))


if __name__ == "__main__":
    main()
