
import json
import joblib
import numpy as np

from pathlib import Path
from collections import deque

from training.extract_landmarks import extract_features


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"


class LandmarkPredictor:

    def __init__(
        self,
        confidence_threshold=0.65,
        smoothing_window=5
    ):

        self.language = "ASL"

        self.confidence_threshold = confidence_threshold
        self.smoothing_window = smoothing_window

        self.models = {}
        self.labels = {}

        self.history = deque(
            maxlen=smoothing_window
        )

        self.flip_orientation = False

        self.load_models()

    # Load trained models

    def load_models(self):

        self.models.clear()
        self.labels.clear()

        for language in ["ASL", "ISL"]:

            name = language.lower()

            if language == "ASL" and (
                MODEL_DIR / "asl_landmark_improved.joblib"
            ).exists() and (
                MODEL_DIR / "asl_landmark_improved_labels.json"
            ).exists():

                model_path = (
                    MODEL_DIR /
                    "asl_landmark_improved.joblib"
                )

                labels_path = (
                    MODEL_DIR /
                    "asl_landmark_improved_labels.json"
                )

                print("Using improved ASL model")

            else:

                model_path = (
                    MODEL_DIR /
                    f"{name}_landmark_model.joblib"
                )

                labels_path = (
                    MODEL_DIR /
                    f"{name}_landmark_labels.json"
                )

            if not model_path.exists():

                print(f"{language} model not found")
                continue

            try:

                model = joblib.load(model_path)

                if model.n_features_in_ != 126:

                    raise ValueError(
                        "Invalid feature dimensions"
                    )

                model.n_jobs = 1
                model.verbose = 0

                labels = [
                    str(label)
                    for label in model.classes_
                ]

                if labels_path.exists():

                    with open(
                        labels_path,
                        "r",
                        encoding="utf-8"
                    ) as file:

                        saved_labels = json.load(file)

                    if isinstance(saved_labels, list):

                        if set(saved_labels) != set(labels):

                            raise ValueError(
                                "Model label mismatch"
                            )

                self.models[language] = model
                self.labels[language] = labels

                print(
                    f"{language} Random Forest loaded"
                )

            except Exception as error:

                print(
                    f"Error loading {language}: {error}"
                )

        self.reset()

    # Language switching

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Language must be ASL or ISL"
            )

        self.language = language

        self.reset()

    # Model readiness

    def is_ready(self):

        return self.language in self.models

    # Reset prediction history

    def reset(self):

        self.history.clear()

    # Change confidence threshold

    def set_threshold(self, threshold):

        threshold = float(threshold)

        if not 0.50 <= threshold <= 0.99:

            raise ValueError(
                "Threshold must be between 0.50 and 0.99"
            )

        self.confidence_threshold = threshold

        self.reset()

    # Orientation control

    def set_orientation(self, flip=False):

        self.flip_orientation = bool(flip)

        self.reset()

    # Prepare landmark features

    def prepare_features(
        self,
        hands,
        frame_width,
        frame_height
    ):

        if not hands:

            return None

        if frame_width <= 0 or frame_height <= 0:

            return None

        prepared_hands = []

        for hand in hands[:2]:

            points = np.asarray(
                hand["landmarks"],
                dtype=np.float32
            ).copy()

            if points.shape != (21, 3):

                continue

            if not np.isfinite(points).all():

                continue

            if self.flip_orientation:

                points[:, 0] = 1.0 - points[:, 0]

            points[:, 0] *= frame_width
            points[:, 1] *= frame_height
            points[:, 2] *= frame_width

            prepared_hands.append(points)

        if not prepared_hands:

            return None

        features = extract_features(
            prepared_hands
        )

        if features is None:

            return None

        features = np.asarray(
            features,
            dtype=np.float32
        ).reshape(-1)

        if features.shape != (126,):

            return None

        if not np.isfinite(features).all():

            return None

        if not np.any(features):

            return None

        return features.reshape(1, 126)

    # Main prediction function

    def predict(self, frame, hands):

        result = {

            "language": self.language,

            "model": "Random Forest",

            "type": "static",

            "sign": "Unknown",

            "confidence": 0.0,

            "accepted": False,

            "status": "Waiting",

            "top_predictions": [],

            "model_ready": self.is_ready()

        }

        if not self.is_ready():

            self.reset()

            result["status"] = "Model not loaded"

            return result

        if not hands:

            self.reset()

            result["status"] = "No hands detected"

            return result

        if frame is None or frame.size == 0:

            self.reset()

            result["status"] = "Invalid camera frame"

            return result

        height, width = frame.shape[:2]

        try:

            features = self.prepare_features(
                hands,
                width,
                height
            )

            if features is None:

                self.reset()

                result["status"] = "Invalid landmarks"

                return result

            model = self.models[self.language]

            probabilities = model.predict_proba(
                features
            )[0]

            if not np.isfinite(probabilities).all():

                self.reset()

                result["status"] = "Invalid prediction"

                return result

            self.history.append(probabilities)

            average = np.mean(
                self.history,
                axis=0
            )

            labels = self.labels[self.language]

            top_indices = np.argsort(
                average
            )[::-1][:3]

            result["top_predictions"] = [

                {
                    "sign": labels[index],

                    "confidence": round(
                        float(average[index]) * 100,
                        2
                    )
                }

                for index in top_indices
            ]

            best_index = int(top_indices[0])

            best_sign = labels[best_index]

            confidence = float(
                average[best_index]
            )

            result["confidence"] = round(
                confidence * 100,
                2
            )

            if len(self.history) < self.smoothing_window:

                result["status"] = "Stabilizing"

                return result

            if confidence >= self.confidence_threshold:

                result["sign"] = best_sign

                result["accepted"] = True

                result["status"] = "Sign recognized"

            else:

                result["status"] = "Low confidence"

            return result

        except Exception as error:

            self.reset()

            result["status"] = (
                f"Prediction error: {error}"
            )

            return result

    # Engine information

    def get_status(self):

        return {

            "language": self.language,

            "model": "Random Forest",

            "model_ready": self.is_ready(),

            "available_models": list(
                self.models.keys()
            ),

            "confidence_threshold": (
                self.confidence_threshold * 100
            ),

            "smoothing_window": (
                self.smoothing_window
            ),

            "flip_orientation": (
                self.flip_orientation
            ),

            "features": 126

        }


# Engine testing

if __name__ == "__main__":

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("LANDMARK PREDICTION ENGINE")
    print("=" * 60)

    predictor = LandmarkPredictor()

    for language in ["ASL", "ISL"]:

        predictor.set_language(language)

        print("\nLanguage:", language)

        for key, value in predictor.get_status().items():

            print(f"{key}: {value}")

        assert predictor.is_ready(), (
            f"{language} model failed to load"
        )

        empty_result = predictor.predict(None, [])

        assert not empty_result["accepted"]

        assert empty_result["status"] == (
            "No hands detected"
        )

    predictor.set_threshold(0.80)

    assert predictor.confidence_threshold == 0.80

    predictor.set_orientation(True)

    assert predictor.flip_orientation is True

    predictor.set_orientation(False)

    predictor.set_threshold(0.65)

    print("\n" + "=" * 60)
    print("ALL ENGINE SMOKE TESTS PASSED")
    print("=" * 60)
