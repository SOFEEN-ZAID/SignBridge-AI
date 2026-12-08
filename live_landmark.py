
import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import time
import joblib
import numpy as np

from pathlib import Path
from collections import deque

from config import CAMERA_INDEX
from core.hand_tracker import HandTracker
from training.extract_landmarks import extract_features

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

models = {}

for language in ["ASL", "ISL"]:

    path = MODEL_DIR / (
        f"{language.lower()}_landmark_model.joblib"
    )

    if path.exists():

        model = joblib.load(path)

        if model.n_features_in_ != 126:
            raise ValueError(
                f"Invalid {language} model features"
            )

        model.n_jobs = 1
        models[language] = model

        print(f"{language} model loaded successfully")

    else:
        print(f"{language} model not trained yet")

if not models:
    raise RuntimeError(
        "Train at least one landmark model first."
    )

language = "ASL" if "ASL" in models else "ISL"

tracker = HandTracker()

cap = cv2.VideoCapture(
    CAMERA_INDEX,
    cv2.CAP_MSMF
)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

history = deque(maxlen=5)

confidence_threshold = 0.65

mirror = True
flip_features = False

previous_time = time.perf_counter()

print("=" * 60)
print("SIGNBRIDGE AI PRO")
print("LIVE LANDMARK RECOGNITION")
print("=" * 60)
print("1: ASL")
print("2: ISL")
print("M: Toggle camera mirroring")
print("F: Flip landmark orientation")
print("Q: Quit")
print("=" * 60)


def predict_sign(hands, width, height):

    points_list = []

    for hand in hands:

        points = np.asarray(
            hand["landmarks"],
            dtype=np.float32
        ).copy()

        if points.shape != (21, 3):
            continue

        if flip_features:
            points[:, 0] = 1.0 - points[:, 0]

        points[:, 0] *= width
        points[:, 1] *= height
        points[:, 2] *= width

        points_list.append(points)

    features = extract_features(points_list)

    if features is None:

        history.clear()

        return "Unknown", 0.0, []

    model = models[language]

    probabilities = model.predict_proba(
        features.reshape(1, -1)
    )[0]

    history.append(probabilities)

    averaged = np.mean(
        history,
        axis=0
    )

    indices = np.argsort(
        averaged
    )[-3:][::-1]

    top3 = [
        (
            str(model.classes_[i]),
            float(averaged[i]) * 100
        )
        for i in indices
    ]

    best_index = int(np.argmax(averaged))

    confidence = float(
        averaged[best_index]
    )

    prediction = str(
        model.classes_[best_index]
    )

    if (
        confidence < confidence_threshold
        or len(history) < 5
    ):
        prediction = "Unknown"

    return prediction, confidence * 100, top3


try:

    if not cap.isOpened():
        raise RuntimeError(
            "Camera could not open"
        )

    while True:

        success, frame = cap.read()

        if not success:
            break

        if mirror:
            frame = cv2.flip(frame, 1)

        frame, hands = tracker.detect(frame)

        height, width = frame.shape[:2]

        current_time = time.perf_counter()

        fps = 1.0 / max(
            current_time - previous_time,
            0.001
        )

        previous_time = current_time

        prediction = "Unknown"
        confidence = 0.0
        top3 = []

        if hands:

            prediction, confidence, top3 = (
                predict_sign(
                    hands,
                    width,
                    height
                )
            )

        else:
            history.clear()

        panel = np.zeros(
            (height, 400, 3),
            dtype=np.uint8
        )

        panel[:] = (25, 20, 15)

        def text(value, y, color=(255, 255, 255),
                 scale=0.65):

            cv2.putText(
                panel,
                value,
                (20, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                scale,
                color,
                2
            )

        text("SIGNBRIDGE AI PRO", 40,
             (255, 220, 0), 0.85)

        text("LANDMARK RECOGNITION", 75,
             (180, 180, 180))

        text(f"Language: {language}", 125)

        text("Model: Random Forest", 160)

        text(f"Hands: {len(hands)}", 195)

        text(f"FPS: {fps:.1f}", 230)

        text("Prediction:", 280)

        color = (
            (0, 255, 0)
            if prediction != "Unknown"
            else (0, 180, 255)
        )

        text(prediction, 340, color, 1.6)

        text(
            f"Confidence: {confidence:.1f}%",
            385
        )

        cv2.rectangle(
            panel,
            (20, 405),
            (380, 425),
            (70, 70, 70),
            -1
        )

        cv2.rectangle(
            panel,
            (20, 405),
            (
                20 + int(360 * confidence / 100),
                425
            ),
            color,
            -1
        )

        text("TOP PREDICTIONS", 465,
             (255, 220, 0))

        for index, (label, score) in enumerate(top3):

            text(
                f"{label}: {score:.1f}%",
                500 + index * 30
            )

        text(
            f"Mirror: {mirror} | Flip: {flip_features}",
            610,
            (180, 180, 180),
            0.55
        )

        text("1: ASL   2: ISL   M: Mirror",
             650, (180, 180, 180), 0.5)

        text("F: Flip orientation   Q: Quit",
             680, (180, 180, 180), 0.5)

        if height < 720:

            panel = cv2.resize(
                panel,
                (400, height)
            )

        combined = np.hstack(
            [frame, panel]
        )

        cv2.imshow(
            "SignBridge AI Pro - Landmark Recognition",
            combined
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        elif key == ord("1"):

            if "ASL" in models:
                language = "ASL"
                history.clear()
            else:
                print("ASL model not available")

        elif key == ord("2"):

            if "ISL" in models:
                language = "ISL"
                history.clear()
            else:
                print("ISL model not available")

        elif key == ord("m"):

            mirror = not mirror
            history.clear()

        elif key == ord("f"):

            flip_features = not flip_features
            history.clear()

finally:

    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
