from pathlib import Path
from collections import Counter

LABEL_DIR = Path("sih dataset/train/labels")

class_names = {
    0: "double_split",
    1: "onion",
    2: "rotten",
    3: "sprout",
}

image_counts = Counter()

for label_file in LABEL_DIR.glob("*.txt"):
    classes_in_image = set()

    for line in label_file.read_text().splitlines():
        if line.strip():
            class_id = int(line.split()[0])
            classes_in_image.add(class_id)

    for class_id in classes_in_image:
        image_counts[class_id] += 1

print("\nImages containing each class:\n")

for class_id, name in class_names.items():
    print(f"{name:15} : {image_counts[class_id]} images")