
import json
import numpy as np
import tensorflow as tf

from pathlib import Path
from collections import deque

from training.preprocessing import prepare_prediction


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"


class SignPredictor:

    def __init__(
        self,
        confidence_threshold=0.80,
        smoothing_window=7
    ):

        self.models = {}
        self.labels = {}

        self.language = "ASL"

        self.confidence_threshold = confidence_threshold

        self.history = deque(
            maxlen=smoothing_window
        )

        self.load_models()

    def load_models(self):

        self.models.clear()
        self.labels.clear()
        self.history.clear()

        for language in ["ASL", "ISL"]:

            name = language.lower()

            model_path = MODEL_DIR / f"{name}_model.keras"

            label_path = MODEL_DIR / f"{name}_labels.json"

            if not model_path.exists() or not label_path.exists():

                print(
                    f"[INFO] {language} model not trained yet."
                )

                continue

            try:

                model = tf.keras.models.load_model(
                    model_path,
                    compile=False
                )

                with open(
                    label_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    labels = json.load(file)

                if model.output_shape[-1] != len(labels):

                    raise ValueError(
                        "Model and label count mismatch."
                    )

                self.models[language] = model
                self.labels[language] = labels

                print(
                    f"[SUCCESS] {language} model loaded."
                )

            except Exception as error:

                print(
                    f"[ERROR] {language}: {error}"
                )

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Unsupported language."
            )

        self.language = language
        self.history.clear()

    def is_ready(self):

        return self.language in self.models

    def reset(self):

        self.history.clear()

    def crop_hands(self, frame, hands):

        if frame is None or not hands:

            return None

        height, width = frame.shape[:2]

        boxes = [
            hand["bbox"]
            for hand in hands
        ]

        x1 = min(box[0] for box in boxes)
        y1 = min(box[1] for box in boxes)

        x2 = max(box[2] for box in boxes)
        y2 = max(box[3] for box in boxes)

        margin = 20

        x1 = max(0, x1 - margin)
        y1 = max(0, y1 - margin)

        x2 = min(width, x2 + margin)
        y2 = min(height, y2 + margin)

        if x2 <= x1 or y2 <= y1:

            return None

        return frame[y1:y2, x1:x2]

    def predict(self, frame, hands):

        result = {

            "language": self.language,
            "sign": "Unknown",
            "confidence": 0.0,
            "accepted": False,
            "status": "Waiting",
            "top_predictions": []

        }

        if not self.is_ready():

            self.reset()

            result["status"] = "Model not trained"

            return result

        if not hands:

            self.reset()

            result["status"] = "No hands detected"

            return result

        crop = self.crop_hands(frame, hands)

        if crop is None:

            self.reset()

            result["status"] = "Invalid hand region"

            return result

        input_data = prepare_prediction(crop)

        if input_data is None:

            self.reset()

            result["status"] = "Preprocessing failed"

            return result

        model = self.models[self.language]

        labels = self.labels[self.language]

        probabilities = model(
            input_data,
            training=False
        ).numpy()[0]

        self.history.append(probabilities)

        smoothed = np.mean(
            self.history,
            axis=0
        )

        best_index = int(np.argmax(smoothed))

        confidence = float(smoothed[best_index])

        result["confidence"] = round(
            confidence * 100,
            2
        )

        top_indices = np.argsort(
            smoothed
        )[::-1][:3]

        result["top_predictions"] = [

            {
                "sign": labels[int(index)],

                "confidence": round(
                    float(smoothed[index]) * 100,
                    2
                )
            }

            for index in top_indices
        ]

        if len(self.history) < self.history.maxlen:

            result["status"] = "Stabilizing"

        elif confidence >= self.confidence_threshold:

            result["sign"] = labels[best_index]

            result["accepted"] = True

            result["status"] = "Sign recognized"

        else:

            result["status"] = "Low confidence"

        return result


if __name__ == "__main__":

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("REAL-TIME PREDICTION ENGINE")
    print("=" * 50)

    predictor = SignPredictor()

    for language in ["ASL", "ISL"]:

        predictor.set_language(language)

        print(
            f"{language} model ready:",
            predictor.is_ready()
        )

        print(
            predictor.predict(None, [])
        )

    print("\nPrediction engine initialized successfully!")
