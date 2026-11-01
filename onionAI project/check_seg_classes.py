from pathlib import Path
from collections import Counter

LABEL_DIR = Path("Onion Segmentation.v7-full.yolov11/train/labels")

CLASS_NAMES = {
    0: "Red-Onion",
    1: "Reference-Object",
    2: "Yellow-Onion",
}

counts = Counter()

for label_file in LABEL_DIR.glob("*.txt"):
    for line in label_file.read_text().splitlines():
        if line.strip():
            class_id = int(line.split()[0])
            counts[class_id] += 1

print("\nSegmentation training object counts:\n")

for class_id, name in CLASS_NAMES.items():
    print(f"{name:20} : {counts[class_id]}")

print("\nTotal objects:", sum(counts.values()))