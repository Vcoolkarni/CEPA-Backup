from pathlib import Path
from collections import Counter
import shutil

SOURCE = Path("sih dataset")
DEST = Path("sih_balanced_v2")

CLASS_NAMES = {
    0: "double_split",
    1: "onion",
    2: "rotten",
    3: "sprout",
}

# Exposure multiplier for images containing each class.
# Rare defects get more exposure.
MULTIPLIER = {
    0: 4,   # double_split
    1: 1,   # onion
    2: 3,   # rotten
    3: 2,   # sprout
}


# ============================================================
# 1. REMOVE OLD V2 IF IT EXISTS
# ============================================================

if DEST.exists():
    print("Removing existing sih_balanced_v2...")
    shutil.rmtree(DEST)


# ============================================================
# 2. CREATE FOLDER STRUCTURE
# ============================================================

for split in ["train", "valid", "test"]:
    (DEST / split / "images").mkdir(parents=True)
    (DEST / split / "labels").mkdir(parents=True)


# ============================================================
# 3. COPY VALIDATION + TEST WITHOUT CHANGES
# ============================================================

for split in ["valid", "test"]:

    source_images = SOURCE / split / "images"
    source_labels = SOURCE / split / "labels"

    copied = 0

    for image in source_images.iterdir():

        if not image.is_file():
            continue

        label = source_labels / f"{image.stem}.txt"

        if not label.exists():
            print(f"WARNING: Missing label for {image.name}")
            continue

        shutil.copy2(
            image,
            DEST / split / "images" / image.name
        )

        shutil.copy2(
            label,
            DEST / split / "labels" / label.name
        )

        copied += 1

    print(f"{split}: {copied} image/label pairs copied unchanged.")


# ============================================================
# 4. READ ONLY VALID TRAINING PAIRS
# ============================================================

train_images = SOURCE / "train" / "images"
train_labels = SOURCE / "train" / "labels"

pairs = []

missing_labels = 0

for image in train_images.iterdir():

    if not image.is_file():
        continue

    label = train_labels / f"{image.stem}.txt"

    if not label.exists():
        missing_labels += 1
        continue

    classes = set()

    for line in label.read_text().splitlines():

        if line.strip():
            class_id = int(line.split()[0])
            classes.add(class_id)

    pairs.append((image, label, classes))


print()
print("========================================")
print("TRAINING DATA CHECK")
print("========================================")
print(f"Training images found : {len(list(train_images.iterdir()))}")
print(f"Valid image/label pairs: {len(pairs)}")
print(f"Missing labels        : {missing_labels}")


# ============================================================
# 5. COUNT ORIGINAL OBJECTS USING VALID PAIRS ONLY
# ============================================================

original_counts = Counter()

for image, label, classes in pairs:

    for line in label.read_text().splitlines():

        if line.strip():
            class_id = int(line.split()[0])
            original_counts[class_id] += 1


print()
print("Original object counts:")
for class_id, name in CLASS_NAMES.items():
    print(f"{name:15} : {original_counts[class_id]}")


# ============================================================
# 6. CREATE BALANCED TRAINING DATASET
# ============================================================

final_counts = Counter()
final_images = 0

for image, label, classes in pairs:

    # Determine how many copies this image receives.
    # If an image contains multiple classes, use the highest
    # required multiplier among those classes.
    multiplier = 1

    for class_id in classes:
        multiplier = max(
            multiplier,
            MULTIPLIER.get(class_id, 1)
        )

    for copy_number in range(multiplier):

        if copy_number == 0:
            prefix = "orig"
        else:
            prefix = f"dup{copy_number}"

        new_name = f"{prefix}_{image.name}"
        new_label_name = f"{prefix}_{label.name}"

        destination_image = (
            DEST / "train" / "images" / new_name
        )

        destination_label = (
            DEST / "train" / "labels" / new_label_name
        )

        shutil.copy2(image, destination_image)
        shutil.copy2(label, destination_label)

        final_images += 1

        # Count objects in this copied label
        for line in label.read_text().splitlines():

            if line.strip():
                class_id = int(line.split()[0])
                final_counts[class_id] += 1


# ============================================================
# 7. CREATE DATA.YAML
# ============================================================

yaml_content = """train: train/images
val: valid/images
test: test/images

nc: 4
names: ['double_split', 'onion', 'rotten', 'sprout']
"""

(DEST / "data.yaml").write_text(yaml_content)


# ============================================================
# 8. FINAL REPORT
# ============================================================

print()
print("========================================")
print("BALANCED V2 DATASET CREATED")
print("========================================")

print(f"Training images: {final_images}")

print()
print("Final object counts:")

for class_id, name in CLASS_NAMES.items():

    old = original_counts[class_id]
    new = final_counts[class_id]

    print(
        f"{name:15} : {old:5} -> {new:5}"
    )

print()
print("Validation: unchanged")
print("Test: unchanged")
print(f"Location: {DEST}")

print("========================================")