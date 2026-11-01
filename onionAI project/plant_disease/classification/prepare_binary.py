"""Build a non-destructive COLD binary research manifest.

This experiment predicts the source dataset's healthy vs any source-labelled
disease distinction. It is not CEPA's four-disease classifier and is not an
approved field deployment dataset.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np


PLANT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = PLANT / "curation" / "external" / "ACQUISITION_MANIFEST.csv"
OUTPUT = Path(__file__).resolve().parent / "derived"
SEED = 20261101
SOURCE_LABELS = {
    "0": "Iris yellow virus",
    "1": "Stemphylium leaf blight and Colletotrichum leaf blight",
    "2": "healthy",
    "3": "purple blotch",
}
FIELDS = [
    "source", "source_revision", "row_index", "original_path", "image_path",
    "original_label_id", "original_label", "binary_label", "source_label_evidence",
    "license", "sha256", "duplicate_group", "canonical_row", "verification_status",
    "split", "hold_reason",
]


class UnionFind:
    def __init__(self, size: int):
        self.parent = list(range(size))

    def find(self, item: int) -> int:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def join(self, a: int, b: int) -> None:
        a, b = self.find(a), self.find(b)
        self.parent[max(a, b)] = min(a, b)


def sift_verified_pairs(rows: list[dict], hamming_limit: int = 16) -> list[tuple[int, int]]:
    """Confirm perceptual-hash candidates with local-feature geometry.

    This remains a conservative duplicate check; different shots of one leaf
    can still evade it without capture-session metadata.
    """
    hashes = [int(row["phash64"], 16) for row in rows]
    candidate_pairs = [
        (i, j)
        for i in range(len(rows))
        for j in range(i + 1, len(rows))
        if (hashes[i] ^ hashes[j]).bit_count() <= hamming_limit
    ]
    sift = cv2.SIFT_create()
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    features: dict[int, tuple] = {}

    def get_features(index: int):
        if index not in features:
            image = cv2.imread(str(PLANT / rows[index]["extracted_path"]), cv2.IMREAD_GRAYSCALE)
            if image is None:
                raise ValueError(f"Image decode failed at row {index}")
            features[index] = sift.detectAndCompute(image, None)
        return features[index]

    confirmed = []
    for i, j in candidate_pairs:
        if rows[i]["sha256"] == rows[j]["sha256"]:
            confirmed.append((i, j))
            continue
        key_a, desc_a = get_features(i)
        key_b, desc_b = get_features(j)
        if desc_a is None or desc_b is None or len(desc_a) < 12 or len(desc_b) < 12:
            continue
        good = [m for m, n in matcher.knnMatch(desc_a, desc_b, k=2) if m.distance < 0.7 * n.distance]
        if len(good) < 12:
            continue
        src = np.float32([key_a[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([key_b[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
        if mask is not None and int(mask.sum()) >= 10 and float(mask.mean()) >= 0.55:
            confirmed.append((i, j))
    return confirmed


def build(rows: list[dict], verified_pairs: list[tuple[int, int]]) -> tuple[list[dict], dict]:
    for row in rows:
        if SOURCE_LABELS.get(row["original_label_id"]) != row["original_label"]:
            raise ValueError(f"Unrecognized COLD source label at row {row.get('row_index', '?')}")
    uf = UnionFind(len(rows))
    sha_first: dict[str, int] = {}
    for index, row in enumerate(rows):
        prior = sha_first.setdefault(row["sha256"], index)
        uf.join(index, prior)
    for i, j in verified_pairs:
        uf.join(i, j)
    grouped = defaultdict(list)
    for index in range(len(rows)):
        grouped[uf.find(index)].append(index)

    held_groups = set()
    by_label = defaultdict(list)
    for root, members in grouped.items():
        labels = {0 if rows[i]["original_label_id"] == "2" else 1 for i in members}
        if len(labels) != 1:
            held_groups.add(root)
        else:
            by_label[next(iter(labels))].append(root)

    rng = random.Random(SEED)
    split_by_root = {}
    for label, roots in by_label.items():
        roots.sort()
        rng.shuffle(roots)
        n_test = round(len(roots) * 0.15)
        n_val = round(len(roots) * 0.15)
        for position, root in enumerate(roots):
            split_by_root[root] = "test" if position < n_test else "val" if position < n_test + n_val else "train"

    output = []
    for index, row in enumerate(rows):
        root = uf.find(index)
        canonical = min(grouped[root])
        status = "held_conflicting_source_labels" if root in held_groups else "source_documented_binary_candidate"
        reason = "conflicting healthy/diseased labels in duplicate group" if root in held_groups else ""
        output.append({
            "source": "COLD/AgML raw", "source_revision": row["source_revision"],
            "row_index": index, "original_path": row["original_path"],
            "image_path": row["extracted_path"], "original_label_id": row["original_label_id"],
            "original_label": row["original_label"],
            "binary_label": "healthy" if row["original_label_id"] == "2" else "source_labelled_diseased",
            "source_label_evidence": "COLD card; cited Data in Brief collection with pathologist assistance",
            "license": "CC BY 4.0 declared by AgML/Mendeley",
            "sha256": row["sha256"], "duplicate_group": f"COLD-{root:04d}",
            "canonical_row": canonical, "verification_status": status,
            "split": "hold" if root in held_groups else split_by_root[root],
            "hold_reason": reason,
        })
    group_counts = Counter((item["split"], item["binary_label"]) for item in output if int(item["row_index"]) == int(item["canonical_row"]))
    summary = {
        "source_rows": len(rows), "distinct_groups": len(grouped),
        "sift_verified_pairs": len(verified_pairs), "held_conflict_groups": len(held_groups),
        "verified_duplicate_row_pairs": [[i, j] for i, j in verified_pairs],
        "canonical_split_label_counts": {f"{split}:{label}": count for (split, label), count in sorted(group_counts.items())},
        "caveat": "Internal source-group-disjoint experiment only; no independent field-site test provenance.",
    }
    return output, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    with SOURCE_MANIFEST.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        path = PLANT / row["extracted_path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Missing or changed COLD image: {row['row_index']}")
    pairs = sift_verified_pairs(rows)
    prepared, summary = build(rows, pairs)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "binary_manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(prepared)
    (args.output / "binary_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
