from ultralytics import YOLO

model = YOLO(
    r"C:\Cepa\onionAI project\runs\detect\runs\sih_v2\yolov8n_4class_balanced\weights\best.pt"
)

if __name__ == "__main__":
    model.train(
        data=r"C:\Cepa\onionAI project\cepa_defect_v2\data.yaml",
        epochs=80,
        imgsz=640,
        batch=16,
        device=0,
        workers=4,
        save=True,
        save_period=5,
        project=r"C:\Cepa\onionAI project\runs\detect",
        name="yolov8n_defect_v2_retry",
        exist_ok=False
    )
