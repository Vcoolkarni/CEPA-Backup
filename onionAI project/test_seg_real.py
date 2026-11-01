from pathlib import Path
from ultralytics import YOLO


MODEL_PATH = (
    r"C:\onionAI project\runs\segmentation"
    r"\onion_size_v1\weights\best.pt"
)

TEST_FOLDER = Path(
    r"C:\onionAI project\Onion Segmentation.v7-full.yolov11"
    r"\test\images"
)


model = YOLO(MODEL_PATH)

images = []

for ext in [".jpg", ".jpeg", ".png"]:
    images.extend(TEST_FOLDER.glob(f"*{ext}"))

if not images:
    print("No test images found.")
    raise SystemExit

image = images[0]

print("\nTesting image:")
print(image)

results = model.predict(
    source=str(image),
    conf=0.05,
    imgsz=640,
    save=True,
    verbose=False
)

result = results[0]

count = (
    len(result.boxes)
    if result.boxes is not None
    else 0
)

print("\n==============================")
print("SEGMENTATION MODEL TEST")
print("==============================")

print("Image:", image.name)
print("Detections:", count)

if result.boxes is not None and len(result.boxes) > 0:

    classes = (
        result.boxes.cls
        .cpu()
        .numpy()
        .astype(int)
    )

    confidence = (
        result.boxes.conf
        .cpu()
        .numpy()
    )

    print("Classes:", classes)
    print("Confidences:", confidence)

    print("\nClass names:")

    for cls, conf in zip(classes, confidence):
        print(
            result.names[int(cls)],
            "=>",
            round(float(conf), 4)
        )

print("\nPrediction image saved automatically.")
