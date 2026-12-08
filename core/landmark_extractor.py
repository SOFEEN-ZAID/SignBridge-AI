
import numpy as np

from collections import deque


SEQUENCE_LENGTH = 30

LANDMARKS_PER_HAND = 21

FEATURES_PER_HAND = 63

TOTAL_FEATURES = 126


class LandmarkExtractor:

    def __init__(
        self,
        sequence_length=SEQUENCE_LENGTH
    ):

        self.sequence_length = sequence_length

        self.sequence = deque(
            maxlen=sequence_length
        )

    def extract(self, hands):

        features = np.zeros(
            TOTAL_FEATURES,
            dtype=np.float32
        )

        if not hands:

            return features

        valid_hands = []

        for hand in hands:

            points = np.asarray(
                hand["landmarks"],
                dtype=np.float32
            )

            if points.shape != (21, 3):
                continue

            if not np.isfinite(points).all():
                continue

            label = hand.get(
                "label", "Unknown"
            ).lower()

            if label not in ["left", "right"]:
                continue

            valid_hands.append(
                (label, points)
            )

        if not valid_hands:

            return features

        all_points = np.concatenate(

            [points for _, points in valid_hands],

            axis=0

        )

        scale = np.max(

            np.linalg.norm(

                all_points[:, :2]
                - all_points[:, :2].mean(axis=0),

                axis=1

            )

        )

        scale = max(float(scale), 0.000001)

        for label, points in valid_hands:

            wrist = points[0].copy()

            normalized = (
                points - wrist
            ) / scale

            # Preserve wrist position so the
            # LSTM can learn hand movement.

            normalized[0] = wrist

            flattened = normalized.flatten()

            if label == "left":

                features[:63] = flattened

            elif label == "right":

                features[63:] = flattened

        return features

    def update(self, hands):

        features = self.extract(hands)

        self.sequence.append(features)

        return self.is_ready()

    def is_ready(self):

        return (
            len(self.sequence)
            == self.sequence_length
        )

    def get_sequence(self):

        if not self.is_ready():

            return None

        return np.asarray(

            self.sequence,

            dtype=np.float32

        )

    def get_model_input(self):

        sequence = self.get_sequence()

        if sequence is None:

            return None

        return np.expand_dims(
            sequence,
            axis=0
        )

    def get_progress(self):

        return round(

            len(self.sequence)
            / self.sequence_length
            * 100,

            2

        )

    def reset(self):

        self.sequence.clear()

    def get_status(self):

        return {

            "frames": len(self.sequence),

            "required_frames": self.sequence_length,

            "features_per_frame": TOTAL_FEATURES,

            "progress": self.get_progress(),

            "ready": self.is_ready()

        }


if __name__ == "__main__":

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("DYNAMIC LANDMARK EXTRACTION")
    print("=" * 50)

    extractor = LandmarkExtractor()

    rng = np.random.default_rng(42)

    # Synthetic hand landmarks for testing

    left_hand = {

        "label": "Left",

        "landmarks": rng.random(
            (21, 3)
        ).tolist()

    }

    right_hand = {

        "label": "Right",

        "landmarks": rng.random(
            (21, 3)
        ).tolist()

    }

    features = extractor.extract(
        [left_hand, right_hand]
    )

    print("Feature shape:", features.shape)

    assert features.shape == (126,)

    print("Feature extraction: PASSED")

    # Check consistent hand ordering

    reversed_features = extractor.extract(
        [right_hand, left_hand]
    )

    assert np.allclose(
        features,
        reversed_features
    )

    print("Hand ordering: PASSED")

    # Test missing hands

    empty_features = extractor.extract([])

    assert np.all(empty_features == 0)

    print("Missing hand handling: PASSED")

    # Test sequence collection

    for frame in range(30):

        extractor.update(
            [left_hand, right_hand]
        )

    sequence = extractor.get_sequence()

    model_input = extractor.get_model_input()

    print("\nSequence shape:", sequence.shape)

    print("Model input shape:", model_input.shape)

    assert sequence.shape == (30, 126)

    assert model_input.shape == (1, 30, 126)

    assert np.isfinite(model_input).all()

    print("Sequence collection: PASSED")

    print("LSTM input compatibility: PASSED")

    print("\nStatus:", extractor.get_status())

    extractor.reset()

    assert not extractor.is_ready()

    print("Sequence reset: PASSED")

    print("\nAll landmark extraction tests passed!")

    print("Landmark extraction engine is ready!")
