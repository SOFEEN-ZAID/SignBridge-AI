
import cv2
import time
import json
import uuid
import numpy as np

from pathlib import Path
from datetime import datetime

from config import CAMERA_INDEX
from core.hand_tracker import HandTracker


BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset"

TARGET = 50
CAPTURE_INTERVAL = 1.0


def main():

    tracker = HandTracker()

    language = "ASL"
    label = "A"
    split = "TRAIN"

    session_id = uuid.uuid4().hex

    collecting = False
    collected = 0
    last_capture = 0

    message = "Press R to start collection"

    cap = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_MSMF
    )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    def get_folder():

        if split == "TRAIN":

            folder = (
                DATASET_DIR /
                language /
                label
            )

        else:

            folder = (
                DATASET_DIR /
                "custom_test" /
                language /
                label
            )

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        return folder

    def valid_hands(hands):

        if not hands or len(hands) > 2:

            return False

        if language == "ASL" and len(hands) != 1:

            return False

        for hand in hands:

            points = np.asarray(
                hand["landmarks"]
            )

            if points.shape != (21, 3):

                return False

            if not np.isfinite(points).all():

                return False

        return True

    def save_sample(frame, hands):

        folder = get_folder()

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

        crop = frame[y1:y2, x1:x2]

        if crop.size == 0:

            return False

        data = {

            "sample_id": sample_id,

            "language": language,

            "label": label,

            "split": split,

            "session_id": session_id,

            "hand_count": len(hands),

            "frame_width": width,

            "frame_height": height,

            "mirrored": False,

            "timestamp": datetime.now().isoformat(),

            "hands": [

                {

                    "label": hand.get(
                        "label",
                        "Unknown"
                    ),

                    "landmarks": np.asarray(
                        hand["landmarks"]
                    ).tolist(),

                    "bbox": [
                        int(v)
                        for v in hand["bbox"]
                    ]

                }

                for hand in hands

            ]

        }

        try:

            if not cv2.imwrite(
                str(image_path),
                crop
            ):

                return False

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

            return True

        except (OSError, cv2.error) as error:

            print("Save error:", error)

            image_path.unlink(missing_ok=True)
            json_path.unlink(missing_ok=True)

            return False

    try:

        if not cap.isOpened():

            print("ERROR: Camera not available")
            return

        cv2.namedWindow(
            "SignBridge Auto Collector",
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            "SignBridge Auto Collector",
            1100,
            700
        )

        while True:

            success, frame = cap.read()

            if not success:

                break

            clean_frame = frame.copy()

            frame, hands = tracker.detect(frame)

            now = time.monotonic()

            folder = get_folder()

            total = sum(
                1 for file in folder.glob("*.json")
                if file.with_suffix(".jpg").exists()
            )

            if collecting:

                if total >= TARGET:

                    collecting = False

                    message = "TARGET COMPLETED"

                    print(
                        f"{language} {label}: "
                        f"{total} samples completed"
                    )

                elif not valid_hands(hands):

                    message = "Show valid hand sign"

                elif now - last_capture >= CAPTURE_INTERVAL:

                    last_capture = now

                    if save_sample(
                        clean_frame,
                        hands
                    ):

                        collected += 1
                        total += 1

                        message = "Sample saved"

                        print(
                            f"{split} | "
                            f"{language} | "
                            f"{label} | "
                            f"{total}/{TARGET}"
                        )

                    else:

                        message = "Sample save failed"

            # Dashboard

            frame = cv2.resize(
                frame,
                (1000, 650)
            )

            cv2.rectangle(
                frame,
                (0, 0),
                (1000, 190),
                (20, 20, 20),
                -1
            )

            def text(value, x, y, color=(255,255,255),
                     size=0.65):

                cv2.putText(
                    frame,
                    str(value),
                    (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    size,
                    color,
                    2,
                    cv2.LINE_AA
                )

            text(
                "SIGNBRIDGE AI - AUTO DATASET COLLECTOR",
                20, 35,
                (255, 220, 50),
                0.85
            )

            text(
                f"Language: {language} | "
                f"Letter: {label} | "
                f"Mode: {split}",
                20, 70
            )

            text(
                f"Samples: {total}/{TARGET} | "
                f"Session saved: {collected}",
                20, 105
            )

            text(
                f"Hands: {len(hands)} | "
                f"Status: {message}",
                20, 140,
                (100, 255, 100)
            )

            progress = min(
                total / TARGET,
                1.0
            )

            cv2.rectangle(
                frame,
                (20, 155),
                (980, 175),
                (70, 70, 70),
                -1
            )

            cv2.rectangle(
                frame,
                (20, 155),
                (20 + int(960 * progress), 175),
                (0, 220, 100),
                -1
            )

            if collecting:

                text(
                    "AUTO CAPTURE ON",
                    700, 225,
                    (0, 0, 255)
                )

            cv2.rectangle(
                frame,
                (0, 565),
                (1000, 650),
                (20, 20, 20),
                -1
            )

            text(
                "1: ASL | 2: ISL | L: Letter | "
                "R: Start | C: Stop",
                20, 600,
                size=0.6
            )

            text(
                "T: Train/Test | Q: Quit",
                20, 630,
                size=0.6
            )

            cv2.imshow(
                "SignBridge Auto Collector",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

            elif key in [ord("1"), ord("2")]:

                collecting = False

                language = (
                    "ASL" if key == ord("1")
                    else "ISL"
                )

                label = "A"
                collected = 0

                message = "Language changed"

            elif key == ord("l"):

                collecting = False

                new_label = input(
                    "Enter letter: "
                ).strip().upper()

                allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

                if language == "ASL":

                    allowed = allowed.replace(
                        "J", ""
                    ).replace("Z", "")

                if (
                    len(new_label) == 1
                    and new_label in allowed
                ):

                    label = new_label
                    collected = 0

                    message = "Letter selected"

                else:

                    message = "Invalid static letter"

            elif key == ord("r"):

                if total >= TARGET:

                    message = "Target already completed"

                else:

                    collecting = True
                    last_capture = now

                    message = "Collecting samples"

            elif key == ord("c"):

                collecting = False

                message = "Collection stopped"

            elif key == ord("t"):

                collecting = False

                split = (
                    "TEST" if split == "TRAIN"
                    else "TRAIN"
                )

                session_id = uuid.uuid4().hex

                collected = 0

                message = f"{split} mode selected"

    finally:

        cap.release()
        tracker.close()
        cv2.destroyAllWindows()

        print("Dataset collector closed")


if __name__ == "__main__":

    main()
