from pathlib import Path
import shutil
import random

# =========================
# SETTINGS
# =========================

SOURCE = Path("sih dataset")
DEST = Path("sih_balanced")

CLASS_NAMES = {
    0: "double_split",
    1: "onion",
    2: "rotten",
    3: "sprout",
}

# How many times images containing each class should be exposed
TARGET_MULTIPLIER = {
    0: 4,   # double_split
    1: 1,   # onion
    2: 3,   # rotten
    3: 2,   # sprout
}

random.seed(42)


# =========================
# PREPARE FOLDERS
# =========================

if DEST.exists():
    print(f"Removing old {DEST}...")
    shutil.rmtree(DEST)

for split in ["train", "valid", "test"]:
    (DEST / split / "images").mkdir(parents=True)
    (DEST / split / "labels").mkdir(parents=True)


# =========================
# COPY VALID + TEST
# =========================

for split in ["valid", "test"]:
    source_images = SOURCE / split / "images"
    source_labels = SOURCE / split / "labels"

    for image in source_images.iterdir():
        if image.is_file():
            shutil.copy2(image, DEST / split / "images" / image.name)

            label = source_labels / f"{image.stem}.txt"

            if label.exists():
                shutil.copy2(label, DEST / split / "labels" / label.name)

print("Validation and test sets copied unchanged.")


# =========================
# READ TRAINING IMAGES
# =========================

train_images = SOURCE / "train" / "images"
train_labels = SOURCE / "train" / "labels"

image_info = []

for image in train_images.iterdir():

    if not image.is_file():
        continue

    label = train_labels / f"{image.stem}.txt"

    if not label.exists():
        continue

    classes = set()

    for line in label.read_text().splitlines():
        if line.strip():
            class_id = int(line.split()[0])
            classes.add(class_id)

    image_info.append((image, label, classes))


print(f"Original training images: {len(image_info)}")


# =========================
# CALCULATE IMAGE COPIES
# =========================

selected = []

for image, label, classes in image_info:

    multiplier = 1

    for class_id in classes:
        multiplier = max(
            multiplier,
            TARGET_MULTIPLIER.get(class_id, 1)
        )

    selected.append((image, label, multiplier))


# =========================
# COPY TRAINING DATA
# =========================

counter = 0

for image, label, multiplier in selected:

    for copy_number in range(multiplier):

        if copy_number == 0:
            new_stem = image.stem
        else:
            new_stem = f"{image.stem}_dup{copy_number}"

        new_image = DEST / "train" / "images" / f"{new_stem}{image.suffix}"
        new_label = DEST / "train" / "labels" / f"{new_stem}.txt"

        shutil.copy2(image, new_image)
        shutil.copy2(label, new_label)

        counter += 1


# =========================
# CREATE DATA.YAML
# =========================

yaml_content = """train: ../train/images
val: ../valid/images
test: ../test/images

nc: 4
names: ['double_split', 'onion', 'rotten', 'sprout']
"""

# Because data.yaml is inside sih_balanced,
# paths need to point to folders inside it.
yaml_content = """train: train/images
val: valid/images
test: test/images

nc: 4
names: ['double_split', 'onion', 'rotten', 'sprout']
"""

(DEST / "data.yaml").write_text(yaml_content)


print()
print("======================================")
print("BALANCED DATASET CREATED")
print("======================================")
print(f"Training images: {counter}")
print("Validation: unchanged")
print("Test: unchanged")
print(f"Location: {DEST}")
print("======================================")