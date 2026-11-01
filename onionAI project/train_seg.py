from pathlib import Path
from ultralytics import YOLO


def main():
    dataset = Path(
        "Onion Segmentation.v7-full.yolov11/data.yaml"
    )

    if not dataset.exists():
        raise FileNotFoundError(
            f"Dataset not found: {dataset}"
        )

    # YOLO11 Nano Instance Segmentation
    model = YOLO("yolo11n-seg.pt")

    model.train(
        data=str(dataset),
        epochs=50,
        imgsz=640,
        batch=8,
        device=0,          # RTX 4050
        patience=10,
        workers=0,         # Windows-safe
        project=str(Path.cwd() / "runs" / "segmentation"),
        name="onion_size_v1",
    )

    print("\n✅ Segmentation training completed.")

    print(
        "Best model:",
        Path(
            "runs/segmentation/onion_size_v1/weights/best.pt"
        )
    )


if __name__ == "__main__":
    main()