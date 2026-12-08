
import json
import numpy as np

from pathlib import Path
from collections import Counter
from extract_landmarks import extract_features


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_DIR = DATASET_DIR / "landmarks"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def prepare_custom_dataset(language):

    language = language.upper()

    source = DATASET_DIR / language

    features_list = []
    labels_list = []

    skipped = 0

    valid_labels = list(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    )

    if language == "ASL":

        valid_labels.remove("J")
        valid_labels.remove("Z")

    print("\nPreparing:", language)

    for label in valid_labels:

        folder = source / label

        if not folder.exists():

            continue

        count = 0

        for file in sorted(folder.glob("*.json")):

            try:

                with open(
                    file,
                    "r",
                    encoding="utf-8"
                ) as f:

                    data = json.load(f)

                width = float(
                    data["frame_width"]
                )

                height = float(
                    data["frame_height"]
                )

                if width <= 0 or height <= 0:

                    raise ValueError(
                        "Invalid frame dimensions"
                    )

                hands = data["hands"]

                if not hands or len(hands) > 2:

                    raise ValueError(
                        "Invalid hand count"
                    )

                if language == "ASL" and len(hands) != 1:

                    raise ValueError(
                        "Expected one ASL hand"
                    )

                prepared_hands = []

                for hand in hands:

                    points = np.asarray(
                        hand["landmarks"],
                        dtype=np.float32
                    ).copy()

                    if points.shape != (21, 3):

                        raise ValueError(
                            "Invalid landmark shape"
                        )

                    if not np.isfinite(points).all():

                        raise ValueError(
                            "Invalid landmark values"
                        )

                    points[:, 0] *= width
                    points[:, 1] *= height
                    points[:, 2] *= width

                    prepared_hands.append(points)

                features = extract_features(
                    prepared_hands
                )

                if features is None:

                    raise ValueError(
                        "Feature extraction failed"
                    )

                features = np.asarray(
                    features,
                    dtype=np.float32
                ).reshape(-1)

                if features.shape != (126,):

                    raise ValueError(
                        "Invalid feature dimensions"
                    )

                if not np.isfinite(features).all():

                    raise ValueError(
                        "Invalid features"
                    )

                if not np.any(features):

                    raise ValueError(
                        "Empty features"
                    )

                features_list.append(features)
                labels_list.append(label)

                count += 1

            except Exception as error:

                skipped += 1

                print(
                    "Skipped:",
                    file.name,
                    error
                )

        print(
            f"{label}: {count} valid samples"
        )

    if not features_list:

        print("No valid custom samples found")

        return

    X = np.asarray(
        features_list,
        dtype=np.float32
    )

    y = np.asarray(labels_list)

    output_path = (
        OUTPUT_DIR /
        f"{language.lower()}_custom_landmarks.npz"
    )

    np.savez_compressed(
        output_path,
        X=X,
        y=y
    )

    print("\n" + "=" * 50)
    print("CUSTOM DATASET SUMMARY")
    print("=" * 50)

    print("Language:", language)
    print("Total valid samples:", len(X))
    print("Skipped samples:", skipped)
    print("Feature shape:", X.shape)
    print("Total classes:", len(set(y)))

    print("\nClass distribution:")

    for label, count in sorted(
        Counter(y).items()
    ):

        print(label, ":", count)

    print("\nSaved to:", output_path)

    print("CUSTOM DATASET PREPARATION COMPLETE")


if __name__ == "__main__":

    prepare_custom_dataset("ASL")
