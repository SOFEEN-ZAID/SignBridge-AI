
import time
import copy
import numpy as np

from core.sign_predictor import SignPredictor
from core.landmark_predictor import LandmarkPredictor
from core.dynamic_predictor import DynamicPredictor


class HybridEngine:

    def __init__(self):

        self.language = "ASL"
        self.mode = "LANDMARK"

        self.static_predictor = SignPredictor()

        self.landmark_predictor = LandmarkPredictor(
            confidence_threshold=0.65
        )

        self.dynamic_predictor = DynamicPredictor()

        self.total_predictions = 0
        self.accepted_predictions = 0
        self.confidence_sum = 0.0

        self.started_at = time.monotonic()

        self.previous_landmarks = None
        self.motion_score = 0.0
        self.motion_threshold = 0.012

        self.last_motion_time = 0.0
        self.dynamic_hold_time = 1.5

        self.dynamic_locked = False
        self.release_started = None

        self.last_dynamic_result = None
        self.last_dynamic_time = 0.0

    # Language selection

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Language must be ASL or ISL"
            )

        self.language = language

        self.static_predictor.set_language(language)
        self.landmark_predictor.set_language(language)
        self.dynamic_predictor.set_language(language)

        self.reset()

    # Model selection

    def set_mode(self, mode):

        mode = mode.upper()

        aliases = {
            "CNN": "STATIC",
            "RF": "LANDMARK",
            "RANDOM FOREST": "LANDMARK",
            "LSTM": "DYNAMIC",
            "HYBRID": "AUTO"
        }

        mode = aliases.get(mode, mode)

        if mode not in [
            "STATIC",
            "LANDMARK",
            "DYNAMIC",
            "AUTO"
        ]:

            raise ValueError(
                "Invalid recognition mode"
            )

        self.mode = mode

        self.reset()

    def get_model_name(self):

        names = {
            "STATIC": "CNN",
            "LANDMARK": "Random Forest",
            "DYNAMIC": "LSTM",
            "AUTO": "AUTO Hybrid"
        }

        return names[self.mode]

    def is_ready(self):

        if self.mode == "STATIC":

            return self.static_predictor.is_ready()

        if self.mode == "LANDMARK":

            return self.landmark_predictor.is_ready()

        if self.mode == "DYNAMIC":

            return self.dynamic_predictor.is_ready()

        return self.landmark_predictor.is_ready()

    # Reset recognition buffers

    def reset(self):

        self.static_predictor.reset()
        self.landmark_predictor.reset()
        self.dynamic_predictor.reset()

        self.previous_landmarks = None
        self.motion_score = 0.0

        self.last_motion_time = 0.0

        self.dynamic_locked = False
        self.release_started = None

        self.last_dynamic_result = None
        self.last_dynamic_time = 0.0

    def set_orientation(self, flip=False):

        self.landmark_predictor.set_orientation(
            flip
        )

        self.reset()

    def set_landmark_threshold(self, threshold):

        self.landmark_predictor.set_threshold(
            threshold
        )

    # Empty prediction

    def empty_result(self, status="Waiting"):

        return {
            "language": self.language,
            "type": "static",
            "sign": "Unknown",
            "confidence": 0.0,
            "accepted": False,
            "status": status,
            "top_predictions": [],
            "sequence_progress": 0
        }

    # Convert unmirrored landmarks into
    # mirrored landmarks for LSTM.

    def mirror_hands(self, hands):

        mirrored = []

        for hand in hands:

            new_hand = copy.deepcopy(hand)

            points = np.asarray(
                hand["landmarks"],
                dtype=np.float32
            ).copy()

            points[:, 0] = 1.0 - points[:, 0]

            new_hand["landmarks"] = points.tolist()

            label = str(
                hand.get("label", "")
            ).lower()

            if label == "left":

                new_hand["label"] = "Right"

            elif label == "right":

                new_hand["label"] = "Left"

            mirrored.append(new_hand)

        return mirrored

    # Detect hand movement

    def detect_motion(self, hands):

        if not hands:

            self.previous_landmarks = None
            self.motion_score = 0.0

            return False

        ordered_hands = sorted(
            hands,
            key=lambda hand: hand["landmarks"][0][0]
        )

        points = np.concatenate([
            np.asarray(
                hand["landmarks"],
                dtype=np.float32
            )[:, :2]

            for hand in ordered_hands
        ], axis=0)

        if (
            self.previous_landmarks is None
            or points.shape !=
            self.previous_landmarks.shape
        ):

            self.previous_landmarks = points.copy()

            self.motion_score = 0.0

            return False

        difference = points - self.previous_landmarks

        movement = float(
            np.mean(
                np.linalg.norm(
                    difference,
                    axis=1
                )
            )
        )

        self.previous_landmarks = points.copy()

        self.motion_score = (
            self.motion_score * 0.6
            + movement * 0.4
        )

        moving = (
            self.motion_score >=
            self.motion_threshold
        )

        if moving:

            self.last_motion_time = time.monotonic()

        return moving

    # Automatic recognition

    def predict_auto(self, frame, hands):

        now = time.monotonic()

        if not hands:

            self.landmark_predictor.reset()
            self.dynamic_predictor.reset()

            self.previous_landmarks = None
            self.motion_score = 0.0
            self.last_motion_time = 0.0

            if self.release_started is None:

                self.release_started = now

            elif now - self.release_started >= 0.4:

                self.dynamic_locked = False

            return self.empty_result(
                "No hands detected"
            )

        self.release_started = None

        if self.dynamic_locked:

            return self.empty_result(
                "Release hand for next sign"
            )

        # ISL uses Random Forest until
        # an ISL LSTM model is trained.

        if (
            self.language == "ISL"
            or not self.dynamic_predictor.is_ready()
        ):

            result = self.landmark_predictor.predict(
                frame,
                hands
            )

            result["type"] = "static"
            result["source_model"] = "Random Forest"

            return result

        # ASL static and dynamic recognition.

        if len(hands) != 1:

            self.landmark_predictor.reset()
            self.dynamic_predictor.reset()

            self.previous_landmarks = None
            self.motion_score = 0.0
            self.last_motion_time = 0.0

            return self.empty_result(
                "Show one hand for ASL"
            )

        moving = self.detect_motion(hands)

        static_result = (
            self.landmark_predictor.predict(
                frame,
                hands
            )
        )

        # LSTM was trained with mirrored input.

        dynamic_hands = self.mirror_hands(hands)

        dynamic_result = (
            self.dynamic_predictor.predict(
                dynamic_hands
            )
        )

        recent_motion = (
            self.last_motion_time > 0
            and now - self.last_motion_time
            <= self.dynamic_hold_time
        )

        # Prioritize a fresh dynamic prediction
        # when recent movement was detected.

        if (
            dynamic_result.get("accepted", False)
            and recent_motion
        ):

            dynamic_result["type"] = "dynamic"

            dynamic_result["source_model"] = "LSTM"

            dynamic_result["status"] = (
                "AUTO: Dynamic sign recognized"
            )

            self.dynamic_locked = True

            self.landmark_predictor.reset()

            return dynamic_result

        # Avoid adding static letters while
        # the user is performing a movement.

        if moving or recent_motion:

            result = dynamic_result.copy()

            result["accepted"] = False
            result["sign"] = "Unknown"
            result["type"] = "dynamic"

            result["source_model"] = "LSTM"

            result["status"] = (
                "AUTO: Analyzing movement"
            )

            self.landmark_predictor.reset()

            return result

        # Otherwise use static recognition.

        static_result["type"] = "static"

        static_result["source_model"] = (
            "Random Forest"
        )

        if static_result.get("accepted"):

            static_result["status"] = (
                "AUTO: Static sign recognized"
            )

        return static_result

    # Main prediction engine

    def predict(self, frame, hands):

        self.total_predictions += 1

        if self.mode == "STATIC":

            result = self.static_predictor.predict(
                frame,
                hands
            )

            result["type"] = "static"
            result["source_model"] = "CNN"

        elif self.mode == "LANDMARK":

            result = self.landmark_predictor.predict(
                frame,
                hands
            )

            result["type"] = "static"

            result["source_model"] = (
                "Random Forest"
            )

        elif self.mode == "DYNAMIC":

            result = self.dynamic_predictor.predict(
                hands
            )

            result["type"] = "dynamic"
            result["source_model"] = "LSTM"

        else:

            result = self.predict_auto(
                frame,
                hands
            )

        result["language"] = self.language
        result["mode"] = self.mode
        result["model"] = self.get_model_name()
        result["model_ready"] = self.is_ready()

        result["motion_score"] = round(
            self.motion_score, 4
        )

        if result.get("accepted"):

            self.accepted_predictions += 1

            self.confidence_sum += float(
                result.get("confidence", 0)
            )

        return result

    # Session statistics

    def get_statistics(self):

        duration = (
            time.monotonic() - self.started_at
        )

        average_confidence = (
            self.confidence_sum
            / self.accepted_predictions

            if self.accepted_predictions

            else 0.0
        )

        acceptance_rate = (
            self.accepted_predictions
            / self.total_predictions * 100

            if self.total_predictions

            else 0.0
        )

        return {
            "language": self.language,
            "mode": self.mode,
            "model": self.get_model_name(),
            "duration": round(duration, 2),

            "total_predictions":
                self.total_predictions,

            "accepted_predictions":
                self.accepted_predictions,

            "average_confidence":
                round(average_confidence, 2),

            "acceptance_rate":
                round(acceptance_rate, 2)
        }

    def get_status(self):

        return {
            "language": self.language,
            "mode": self.mode,

            "active_model":
                self.get_model_name(),

            "static_model_ready":
                self.static_predictor.is_ready(),

            "landmark_model_ready":
                self.landmark_predictor.is_ready(),

            "dynamic_model_ready":
                self.dynamic_predictor.is_ready(),

            "active_model_ready":
                self.is_ready(),

            "available_static_models":
                list(
                    self.static_predictor.models.keys()
                ),

            "available_landmark_models":
                list(
                    self.landmark_predictor.models.keys()
                ),

            "available_dynamic_models":
                list(
                    self.dynamic_predictor.models.keys()
                ),

            "landmark_threshold":
                self.landmark_predictor
                .confidence_threshold * 100,

            "auto_mode_available": True,

            "motion_threshold":
                self.motion_threshold
        }

    def reset_statistics(self):

        self.total_predictions = 0
        self.accepted_predictions = 0
        self.confidence_sum = 0.0

        self.started_at = time.monotonic()

    def reload_models(self):

        self.static_predictor.load_models()
        self.landmark_predictor.load_models()
        self.dynamic_predictor.load_models()

        self.set_language(self.language)

    def close(self):

        self.dynamic_predictor.close()


if __name__ == "__main__":

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("INTELLIGENT HYBRID AI ENGINE")
    print("=" * 60)

    engine = HybridEngine()

    try:

        for language in ["ASL", "ISL"]:

            engine.set_language(language)

            print("\nLANGUAGE:", language)

            for mode in [
                "STATIC",
                "LANDMARK",
                "DYNAMIC",
                "AUTO"
            ]:

                engine.set_mode(mode)

                print(
                    engine.get_model_name(),
                    "| Ready:",
                    engine.is_ready()
                )

                if mode != "DYNAMIC":

                    assert engine.is_ready()

                result = engine.predict(None, [])

                assert not result["accepted"]

                print(
                    "Empty input:",
                    result["status"]
                )

        print("\n" + "=" * 60)
        print("ALL HYBRID ENGINE TESTS PASSED")
        print("AUTO MODE READY")
        print("=" * 60)

    finally:

        engine.close()
