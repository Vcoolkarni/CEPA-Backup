"""Single segmentation pass and existing 50 x 50 mm reference calibration."""
from pathlib import Path
import threading
import config
import numpy as np

MODEL_PATH = config.SEGMENTATION_MODEL_PATH
REFERENCE_WIDTH_MM = config.REFERENCE_WIDTH_MM
REFERENCE_HEIGHT_MM = config.REFERENCE_HEIGHT_MM
RED_ONION, REFERENCE_OBJECT, YELLOW_ONION = 0, 1, 2
model = None
_model_lock = threading.Lock()


def get_model():
    global model
    if model is None:
        if not MODEL_PATH.is_file():
            raise FileNotFoundError(f"Segmentation checkpoint missing: {MODEL_PATH}")
        from ultralytics import YOLO
        loaded = YOLO(str(MODEL_PATH))
        if loaded.names != config.SEGMENTATION_CLASSES:
            raise ValueError(f"Unexpected segmentation classes: {loaded.names}")
        model = loaded
    return model


def get_mask_dimensions(mask):
    ys, xs = np.where(mask > 0)
    return (0, 0) if len(xs) == 0 else (int(xs.max()-xs.min()+1), int(ys.max()-ys.min()+1))


def calculate_scale(reference_mask):
    w, h = get_mask_dimensions(reference_mask)
    return None if w <= 0 or h <= 0 else (REFERENCE_WIDTH_MM/w, REFERENCE_HEIGHT_MM/h)


def calculate_onion_diameter(onion_mask, scale_x, scale_y):
    w, h = get_mask_dimensions(onion_mask)
    return None if w <= 0 or h <= 0 else float(max(w*scale_x, h*scale_y))


def failure(code, message, status="not_assessable", **extra):
    return {"success": False, "status": status, "error_code": code, "message": message,
            "onion_count": 0, "onions": [], **extra}


def read_image(image_path):
    """Decode locally, including Windows Unicode paths."""
    import cv2
    path = Path(str(image_path).strip().strip('"'))
    try:
        if not path.is_file():
            return None, failure("invalid_image_path", "Image path does not identify an existing file.", "error")
        image = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
    except (OSError, ValueError, cv2.error) as exc:
        return None, failure("corrupt_image", f"Cannot read image: {exc}", "error")
    if image is None:
        return None, failure("corrupt_image", "Image could not be decoded.", "error")
    return image, None


def measure_segmentation(result):
    """Return detected onions even when physical reference calibration is unavailable."""
    if result.masks is None or result.boxes is None or len(result.boxes) == 0:
        return failure("no_segmentation_masks", "No segmentation masks detected. Retake with the controlled reference setup.")
    masks = result.masks.data.cpu().numpy()
    classes = result.boxes.cls.cpu().numpy().astype(int)
    confidences = result.boxes.conf.cpu().numpy()
    boxes = result.boxes.xyxy.cpu().numpy()
    if not (len(masks) == len(classes) == len(boxes) == len(confidences)):
        raise ValueError("Segmentation masks and boxes have inconsistent lengths.")

    references = [i for i, cls in enumerate(classes) if cls == REFERENCE_OBJECT]
    onion_indexes = [i for i, cls in enumerate(classes) if cls in (RED_ONION, YELLOW_ONION)]
    detected = len(onion_indexes)
    if detected == 0:
        return failure(
            "no_onions",
            "No onions detected.",
            detected_onion_count=0,
        )

    rejected = []
    for i in onion_indexes:
        width, height = get_mask_dimensions(masks[i])
        if width <= 0 or height <= 0:
            rejected.append({"detection_index": i, "reason": "Empty onion mask"})
    if rejected:
        return failure(
            "invalid_onion_mask",
            "One or more onion masks cannot be processed; retake image.",
            rejected_onions=rejected,
            detected_onion_count=detected,
        )

    if not references:
        onions = [
            {
                "id": i + 1,
                "detection_index": i,
                "type": config.SEGMENTATION_CLASSES[int(classes[i])],
                "confidence": round(float(confidences[i]), 4),
                "diameter_mm": None,
                "box": [float(v) for v in boxes[i]],
            }
            for i in onion_indexes
        ]
        return {
            "success": True,
            "status": "completed_without_size",
            "message": "Onions detected, but the 50 x 50 mm reference object was not detected. Physical size and grade are unavailable.",
            "reference": None,
            "measurement_available": False,
            "onion_count": len(onions),
            "detected_onion_count": detected,
            "onions": onions,
        }

    ref = max(references, key=lambda i: confidences[i])
    scale = calculate_scale(masks[ref])
    if scale is None:
        return failure("invalid_reference_mask", "Reference mask has no measurable area.")
    reference = {
        "width_mm": REFERENCE_WIDTH_MM,
        "height_mm": REFERENCE_HEIGHT_MM,
        "confidence": round(float(confidences[ref]), 4),
        "scale_x_mm_per_pixel": float(scale[0]),
        "scale_y_mm_per_pixel": float(scale[1]),
        "method": "Maximum axis-aligned mask dimension; reference and onions in the same capture plane",
    }
    onions = []
    for i in onion_indexes:
        diameter = calculate_onion_diameter(masks[i], *scale)
        if diameter is None:
            return failure(
                "invalid_onion_mask",
                "One or more onion masks cannot be measured; retake image.",
                reference=reference,
                detected_onion_count=detected,
            )
        onions.append(
            {
                "id": i + 1,
                "detection_index": i,
                "type": config.SEGMENTATION_CLASSES[int(classes[i])],
                "confidence": round(float(confidences[i]), 4),
                "diameter_mm": diameter,
                "box": [float(v) for v in boxes[i]],
            }
        )
    return {
        "success": True,
        "status": "success",
        "reference": reference,
        "measurement_available": True,
        "onion_count": len(onions),
        "detected_onion_count": detected,
        "onions": onions,
    }


def measure_image(image_path, *, image=None):
    if image is None:
        image, error = read_image(image_path)
        if error:
            return error
    try:
        with _model_lock:
            results = get_model().predict(source=image, conf=config.SEGMENTATION_CONFIDENCE,
                                          imgsz=config.IMAGE_SIZE, device=config.DEVICE,
                                          save=False, verbose=False)
        if not results:
            return failure("no_segmentation_masks", "Segmentation produced no result.")
        return measure_segmentation(results[0])
    except Exception as exc:
        return failure("inference_exception", f"Segmentation failed: {type(exc).__name__}: {exc}", "error")


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("image", nargs="?")
    args = parser.parse_args()
    print(json.dumps(measure_image(args.image or input("Enter image path: ")), indent=2, allow_nan=False))

