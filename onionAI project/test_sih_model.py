from pathlib import Path
from ultralytics import YOLO

MODEL = Path(
    r"runs\detect\runs\sih\yolov8n_4class-3\weights\best.pt"
)

TEST_DIR = Path(r"sih dataset\test\images")

model = YOLO(str(MODEL))

print("Model loaded:")
print(model.names)

print("\nRunning test-set inference...")

results = model.predict(
    source=str(TEST_DIR),
    device=0,
    conf=0.25,
    save=True,
)

print("\n✅ Test inference completed.")
print("Predictions saved in runs/detect/")