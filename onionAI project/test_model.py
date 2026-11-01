from pathlib import Path
import torch
from ultralytics import YOLO

# Path to our trained OnionAI model
MODEL_PATH = Path("runs/detect/train-2/weights/best.pt")

# Check that the model exists
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

# Show GPU information
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())

if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))
else:
    print("GPU: None")

# Load our trained model
model = YOLO(str(MODEL_PATH))

print("\nModel loaded successfully!")
print("Classes:", model.names)

# Use one test image from our dataset
TEST_DIR = Path("Onion detection.v1i.yolov8/test/images")

test_images = list(TEST_DIR.glob("*.jpg")) + list(TEST_DIR.glob("*.jpeg")) + list(TEST_DIR.glob("*.png"))

if not test_images:
    raise FileNotFoundError(f"No test images found in: {TEST_DIR}")

image_path = test_images[0]

print(f"\nTesting image: {image_path.name}")

# Run inference on RTX 4050
results = model.predict(
    source=str(image_path),
    device=0,
    conf=0.25,
    save=True,
)

print("\n✅ Inference completed successfully.")
print("Result saved by Ultralytics.")