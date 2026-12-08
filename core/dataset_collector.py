
import cv2
import json
import re
import uuid

from datetime import datetime

from config import DATASET_DIR, LANGUAGES


class DatasetCollector:

    def __init__(self):

        self.language = "ASL"
        self.label = None

    def set_language(self, language):

        if language not in LANGUAGES:
            raise ValueError("Invalid language")

        self.language = language
        self.label = None

    def set_label(self, label):

        label = label.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9_-]{1,30}",
            label
        ):
            raise ValueError("Invalid sign label")

        self.label = label

    def get_folder(self):

        if not self.label:
            return None

        folder = (
            DATASET_DIR
            / self.language
            / self.label
        )

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        return folder

    def count_samples(self):

        folder = self.get_folder()

        if folder is None:
            return 0

        return len(list(folder.glob("*.json")))

    def save_sample(self, frame, hands):

        if not hands or not self.label:
            return False

        folder = self.get_folder()

        sample_id = uuid.uuid4().hex

        image_path = folder / f"{sample_id}.jpg"

        json_path = folder / f"{sample_id}.json"

        height, width = frame.shape[:2]

        x1 = max(
            0,
            min(h["bbox"][0] for h in hands) - 15
        )

        y1 = max(
            0,
            min(h["bbox"][1] for h in hands) - 15
        )

        x2 = min(
            width,
            max(h["bbox"][2] for h in hands) + 15
        )

        y2 = min(
            height,
            max(h["bbox"][3] for h in hands) + 15
        )

        cropped = frame[y1:y2, x1:x2]

        if cropped.size == 0:
            return False

        saved = cv2.imwrite(
            str(image_path),
            cropped
        )

        if not saved:
            return False

        data = {
            "sample_id": sample_id,
            "language": self.language,
            "label": self.label,
            "hand_count": len(hands),
            "timestamp": datetime.now().isoformat(),
            "frame_width": width,
            "frame_height": height,
            "hands": hands
        }

        try:

            with open(
                json_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    indent=2
                )

        except OSError:

            image_path.unlink(missing_ok=True)
            json_path.unlink(missing_ok=True)

            return False

        return True
