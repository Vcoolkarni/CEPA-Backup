from pathlib import Path
from ultralytics import YOLO
import cv2

MODEL_PATH = Path("runs/detect/runs/sih_v2/yolov8n_4class_balanced/weights/best.pt")
TEST_DIR = Path("sih dataset/test/images")
OUTPUT_DIR = Path("v2_predictions")

def main():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    if not TEST_DIR.exists():
        raise FileNotFoundError(f"Test directory not found: {TEST_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(MODEL_PATH))

    print(f"Model: {MODEL_PATH}")
    print(f"Classes: {model.names}")
    print("\nRunning V2 test inference...\n")

    images = []
    for ext in ["*.jpg", "*.jpeg", "*.png"]:
        images.extend(TEST_DIR.glob(ext))

    print(f"Test images found: {len(images)}\n")

    results = model.predict(
        source=[str(img) for img in images],
        device=0,
        conf=0.25,
        save=False
    )

    for image_path, result in zip(images, results):
        plotted = result.plot()
        output_path = OUTPUT_DIR / image_path.name
        cv2.imwrite(str(output_path), plotted)
        print(f"Saved: {output_path}")

    print("\n========================================")
    print("V2 TEST INFERENCE COMPLETED")
    print("========================================")
    print(f"Predictions saved to: {OUTPUT_DIR.resolve()}")

if __name__ == "__main__":
    main()
