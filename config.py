
from pathlib import Path

PROJECT_NAME = "SignBridge AI Pro"
VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720

MAX_HANDS = 2

DETECTION_CONFIDENCE = 0.7
TRACKING_CONFIDENCE = 0.7

LANGUAGES = ["ASL", "ISL"]

for folder in [
    DATASET_DIR / "ASL",
    DATASET_DIR / "ISL",
    MODEL_DIR,
    REPORT_DIR
]:
    folder.mkdir(parents=True, exist_ok=True)
