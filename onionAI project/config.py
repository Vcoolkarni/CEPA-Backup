"""Portable, offline demo configuration. All grading rules are prototype rules."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SEGMENTATION_MODEL_PATH = PROJECT_ROOT / "runs/segmentation/onion_size_v1/weights/best.pt"
DEFECT_MODEL_PATH = PROJECT_ROOT / "runs/detect/runs/sih_v2/yolov8n_4class_balanced/weights/best.pt"
REFERENCE_WIDTH_MM = 50.0
REFERENCE_HEIGHT_MM = 50.0
MIN_DIAMETER_MM = 45.0
MAX_DIAMETER_MM = 65.0
SEGMENTATION_CONFIDENCE = 0.05
DEFECT_CONFIDENCE = 0.25
IMAGE_SIZE = 640
DEVICE = os.environ.get("ONIONAI_DEVICE", "cpu")
SUPPORTED_DEFECTS = ("rotten", "sprout", "double_split")
SEGMENTATION_CLASSES = {0: "Red-Onion", 1: "Reference-Object", 2: "Yellow-Onion"}
DEFECT_CLASSES = {0: "double_split", 1: "onion", 2: "rotten", 3: "sprout"}
MAX_DEFECT_DISTANCE_RATIO = 0.60
ASSOCIATION_AMBIGUITY_MARGIN = 0.15
SCHEMA_VERSION = "1.0"
APP_VERSION = "demo-1.0"
RULE_VERSION = "prototype-45-65-v1"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
REPORT_DIR = PROJECT_ROOT / "reports"
# Set before importing Ultralytics; no downloads or automatic installation.
os.environ["YOLO_OFFLINE"] = "true"
os.environ["YOLO_AUTOINSTALL"] = "false"


def model_metadata():
    from importlib.metadata import PackageNotFoundError, version
    try:
        runtime = version("ultralytics")
    except PackageNotFoundError:
        runtime = "not installed"
    return {
        "app_version": APP_VERSION, "ultralytics_version": runtime, "device": DEVICE,
        "segmentation": {"checkpoint": SEGMENTATION_MODEL_PATH.relative_to(PROJECT_ROOT).as_posix(),
                         "classes": SEGMENTATION_CLASSES},
        "defects": {"checkpoint": DEFECT_MODEL_PATH.relative_to(PROJECT_ROOT).as_posix(),
                    "classes": DEFECT_CLASSES},
    }


def grading_rules():
    return {"version": RULE_VERSION, "prototype": True,
            "min_diameter_mm": MIN_DIAMETER_MM, "max_diameter_mm": MAX_DIAMETER_MM,
            "grade_a": "Inclusive size range and no supported visual defect; unresolved association requires review",
            "urs": "Any assessed onion outside the size range or with a supported defect",
            "supported_damage": "double_split only; bruising and cuts are not assessed",
            "reference_mm": [REFERENCE_WIDTH_MM, REFERENCE_HEIGHT_MM],
            "segmentation_confidence": SEGMENTATION_CONFIDENCE,
            "defect_confidence": DEFECT_CONFIDENCE}
