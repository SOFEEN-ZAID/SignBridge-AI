
import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import json
import numpy as np
import tensorflow as tf

from pathlib import Path
from config import CAMERA_INDEX
from core.hand_tracker import HandTracker
from training.preprocessing import prepare_prediction

BASE_DIR = Path(__file__).resolve().parent

model = tf.keras.models.load_model(
    BASE_DIR / "models" / "asl_model.keras",
    compile=False
)

with open(
    BASE_DIR / "models" / "asl_labels.json",
    "r"
) as file:
    labels = json.load(file)

tracker = HandTracker()

cap = cv2.VideoCapture(
    CAMERA_INDEX,
    cv2.CAP_MSMF
)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

mirror = True
margin_ratio = 0.15

print("=" * 55)
print("SIGNBRIDGE AI PRO - LIVE DIAGNOSTICS")
print("=" * 55)
print("M: Toggle camera mirroring")
print("+: Increase crop margin")
print("-: Decrease crop margin")
print("Q: Quit")
print("=" * 55)


def get_prediction(image):

    input_data = prepare_prediction(image)

    if input_data is None:
        return [], None

    probabilities = model(
        input_data,
        training=False
    ).numpy()[0]

    indices = np.argsort(probabilities)[-3:][::-1]

    results = [
        (
            labels[int(i)],
            float(probabilities[i]) * 100
        )
        for i in indices
    ]

    preview = np.clip(
        input_data[0], 0, 255
    ).astype(np.uint8)

    preview = cv2.cvtColor(
        preview,
        cv2.COLOR_RGB2BGR
    )

    preview = cv2.resize(
        preview,
        (300, 300)
    )

    return results, preview


try:

    if not cap.isOpened():
        raise RuntimeError("Camera could not open")

    while True:

        success, frame = cap.read()

        if not success:
            break

        if mirror:
            frame = cv2.flip(frame, 1)

        clean_frame = frame.copy()

        display, hands = tracker.detect(frame)

        height, width = clean_frame.shape[:2]

        panel = np.zeros(
            (480, 640, 3),
            dtype=np.uint8
        )

        cv2.putText(
            panel,
            "CNN INPUT DIAGNOSTICS",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 200, 0),
            2
        )

        if hands:

            points = np.concatenate([
                np.asarray(hand["landmarks"])
                for hand in hands
            ])

            xs = points[:, 0] * width
            ys = points[:, 1] * height

            x_min = int(xs.min())
            x_max = int(xs.max())

            y_min = int(ys.min())
            y_max = int(ys.max())

            hand_size = max(
                x_max - x_min,
                y_max - y_min
            )

            margin = int(
                hand_size * margin_ratio
            )

            x1 = max(0, x_min - margin)
            y1 = max(0, y_min - margin)

            x2 = min(width, x_max + margin)
            y2 = min(height, y_max + margin)

            crop = clean_frame[y1:y2, x1:x2]

            if crop.size > 0:

                normal, preview1 = get_prediction(
                    crop
                )

                flipped, preview2 = get_prediction(
                    cv2.flip(crop, 1)
                )

                cv2.rectangle(
                    display,
                    (x1, y1),
                    (x2, y2),
                    (255, 255, 0),
                    2
                )

                if preview1 is not None:

                    panel[65:365, 10:310] = preview1

                    cv2.putText(
                        panel,
                        "NORMAL INPUT",
                        (10, 55),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (255, 255, 255),
                        1
                    )

                if preview2 is not None:

                    panel[65:365, 330:630] = preview2

                    cv2.putText(
                        panel,
                        "FLIPPED INPUT",
                        (330, 55),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (255, 255, 255),
                        1
                    )

                for index, (label, score) in enumerate(normal):

                    cv2.putText(
                        panel,
                        f"{label}: {score:.2f}%",
                        (15, 390 + index * 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )

                for index, (label, score) in enumerate(flipped):

                    cv2.putText(
                        panel,
                        f"{label}: {score:.2f}%",
                        (335, 390 + index * 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )

        else:

            cv2.putText(
                panel,
                "Show your hand to the camera",
                (30, 220),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

        cv2.putText(
            display,
            f"Margin: {margin_ratio:.2f} | Mirror: {mirror}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        cv2.imshow("Live Camera", display)

        cv2.imshow("CNN Diagnostics", panel)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        elif key == ord("m"):
            mirror = not mirror

        elif key in (ord("+"), ord("=")):
            margin_ratio = min(
                0.60,
                margin_ratio + 0.05
            )

        elif key == ord("-"):
            margin_ratio = max(
                0.05,
                margin_ratio - 0.05
            )

finally:

    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
