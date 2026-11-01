from pathlib import Path
from ultralytics import YOLO


def main():
    dataset = Path("sih dataset/data.yaml")

    if not dataset.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset}")

    # Start from pretrained YOLOv8 Nano weights.
    model = YOLO("yolov8n.pt")

    model.train(
        data=str(dataset),
        epochs=50,
        imgsz=640, 
        batch=8,
        device=0,          # RTX 4050
        patience=15,
        workers=0,         # important for Windows
        project="runs/sih",
        name="yolov8n_4class",
    )

    print("\n✅ SIH training completed.")
    print(
        "Best model:",
        Path("runs/sih/yolov8n_4class/weights/best.pt")
    )


if __name__ == "__main__":
    main()