
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import json
import time
import numpy as np
import tensorflow as tf

from pathlib import Path
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from core.landmark_extractor import LandmarkExtractor


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"

SAMPLE_FPS = 20
SEQUENCE_LENGTH = 30
FEATURES = 126


class DynamicPredictor:

    def __init__(self, confidence_threshold=0.85):

        self.confidence_threshold = confidence_threshold
        self.language = "ASL"

        self.models = {}
        self.labels = {}

        self.extractor = LandmarkExtractor()
        self.history = deque(maxlen=3)

        self.last_sample_time = None
        self.last_prediction_time = 0

        self.prediction_interval = 0.50

        self.executor = ThreadPoolExecutor(max_workers=1)

        self.future = None
        self.generation = 0
        self.future_generation = -1

        self.latest_result = None
        self.latest_result_time = 0

        self.load_models()

    def load_models(self):

        self.reset()

        self.models.clear()
        self.labels.clear()

        for language in ["ASL", "ISL"]:

            name = language.lower()

            model_path = (
                MODEL_DIR / f"{name}_lstm.keras"
            )

            labels_path = (
                MODEL_DIR / f"{name}_lstm_labels.json"
            )

            if not model_path.exists():

                print(
                    f"{language} LSTM model not trained yet."
                )

                continue

            if not labels_path.exists():

                print(f"{language} LSTM labels missing.")
                continue

            try:

                model = tf.keras.models.load_model(
                    str(model_path),
                    compile=False
                )

                labels = json.loads(
                    labels_path.read_text(
                        encoding="utf-8"
                    )
                )

                if tuple(model.input_shape[1:]) != (
                    SEQUENCE_LENGTH,
                    FEATURES
                ):

                    raise ValueError(
                        "Incorrect model input shape"
                    )

                if model.output_shape[-1] != len(labels):

                    raise ValueError(
                        "Model and labels do not match"
                    )

                self.models[language] = model
                self.labels[language] = labels

                print(
                    f"{language} LSTM loaded successfully."
                )

            except Exception as error:

                print(
                    f"Error loading {language}: {error}"
                )

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError("Invalid language")

        self.language = language
        self.reset()

    def is_ready(self):

        return self.language in self.models

    def reset(self):

        self.generation += 1

        self.extractor.reset()
        self.history.clear()

        self.last_sample_time = None
        self.last_prediction_time = 0

        self.latest_result = None
        self.latest_result_time = 0

        if self.future is not None:

            if self.future.cancel():

                self.future = None

    def empty_result(self):

        return {
            "language": self.language,
            "type": "dynamic",
            "sign": "Unknown",
            "confidence": 0.0,
            "accepted": False,
            "status": "Waiting",
            "sequence_progress": 0,
            "top_predictions": []
        }

    @staticmethod
    def run_inference(model, model_input):

        return model(
            model_input,
            training=False
        ).numpy()[0]

    def process_probabilities(self, probabilities):

        result = self.empty_result()
        result["sequence_progress"] = 100

        if not np.isfinite(probabilities).all():

            result["status"] = "Invalid prediction"
            self.history.clear()

            return result

        self.history.append(probabilities)

        average = np.mean(
            np.asarray(self.history),
            axis=0
        )

        labels = self.labels[self.language]

        best_index = int(np.argmax(average))

        confidence = float(average[best_index])
        sign = labels[best_index]

        result["confidence"] = round(
            confidence * 100, 2
        )

        top_indices = np.argsort(average)[::-1][:3]

        result["top_predictions"] = [
            {
                "sign": labels[int(index)],
                "confidence": round(
                    float(average[index]) * 100, 2
                )
            }
            for index in top_indices
        ]

        if len(self.history) < 3:

            result["status"] = "Stabilizing"

        elif sign.upper() in [
            "OTHER", "UNKNOWN", "NOTHING"
        ]:

            result["status"] = "No supported sign"

        elif confidence >= self.confidence_threshold:

            result["sign"] = sign
            result["accepted"] = True
            result["status"] = "Dynamic sign recognized"

        else:

            result["status"] = "Low confidence"

        return result

    def predict(self, hands):

        result = self.empty_result()

        if not self.is_ready():

            result["status"] = "LSTM model not trained"
            return result

        if not hands:

            self.reset()

            result["status"] = "No hands detected"
            return result

        now = time.monotonic()

        # Reset if the camera has a long interruption.

        if self.last_sample_time is not None:

            if now - self.last_sample_time > 0.5:

                self.reset()

        # Collect frames without blocking the camera.

        if (
            self.last_sample_time is None
            or now - self.last_sample_time >= 1 / SAMPLE_FPS
        ):

            self.extractor.update(hands)
            self.last_sample_time = now

        progress = round(
            len(self.extractor.sequence)
            / SEQUENCE_LENGTH * 100
        )

        result["sequence_progress"] = progress

        # Read finished background prediction.

        fresh_result = None

        if self.future is not None:

            if self.future.done():

                try:

                    probabilities = self.future.result()

                    if (
                        self.future_generation
                        == self.generation
                    ):

                        fresh_result = (
                            self.process_probabilities(
                                probabilities
                            )
                        )

                        self.latest_result = fresh_result.copy()

                        self.latest_result_time = now

                except Exception as error:

                    print("LSTM inference error:", error)

                    self.latest_result = None
                    self.history.clear()

                    result["status"] = "Inference error"

                finally:

                    self.future = None

        if not self.extractor.is_ready():

            result["status"] = (
                f"Collecting movement: {progress}%"
            )

            return result

        # Submit inference to the background thread.

        if (
            self.future is None
            and now - self.last_prediction_time
            >= self.prediction_interval
        ):

            model_input = np.array(
                self.extractor.get_model_input(),
                dtype=np.float32,
                copy=True
            )

            model = self.models[self.language]

            self.future_generation = self.generation

            self.future = self.executor.submit(
                self.run_inference,
                model,
                model_input
            )

            self.last_prediction_time = now

        # Only fresh predictions can insert letters.

        if fresh_result is not None:

            return fresh_result

        # Keep recent confidence visible between predictions.

        if (
            self.latest_result is not None
            and now - self.latest_result_time <= 1.5
        ):

            result = self.latest_result.copy()

            result["accepted"] = False

            result["status"] = "Tracking movement"

            return result

        result["sequence_progress"] = 100
        result["status"] = "Analyzing movement"

        return result

    def get_status(self):

        return {
            "language": self.language,
            "model_ready": self.is_ready(),
            "available_models": list(self.models.keys()),
            "confidence_threshold":
                self.confidence_threshold,
            "sequence_length": SEQUENCE_LENGTH,
            "sample_fps": SAMPLE_FPS,
            "background_inference": True
        }

    def close(self):

        self.reset()

        self.executor.shutdown(
            wait=True,
            cancel_futures=True
        )


if __name__ == "__main__":

    predictor = DynamicPredictor()

    try:

        print("=" * 50)
        print("SIGNBRIDGE AI PRO")
        print("OPTIMIZED DYNAMIC PREDICTOR")
        print("=" * 50)

        print(predictor.get_status())

        print(predictor.predict([]))

        print("Dynamic engine initialized!")

    finally:

        predictor.close()
