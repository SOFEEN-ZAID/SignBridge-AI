
import json
import joblib
import numpy as np

from pathlib import Path
from collections import Counter

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report
)

from extract_landmarks import extract_features


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset"
LANDMARK_DIR = DATASET_DIR / "landmarks"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

MIN_CUSTOM_SAMPLES = 30
CUSTOM_WEIGHT = 5


def load_dataset(path):

    with np.load(path, allow_pickle=False) as data:

        X = data["X"]
        y = data["y"]

    if X.ndim != 2 or X.shape[1] != 126:

        raise ValueError("Invalid feature dimensions")

    if len(X) != len(y):

        raise ValueError("Dataset length mismatch")

    if not np.isfinite(X).all():

        raise ValueError("Invalid landmark values")

    return X, y


def load_camera_test():

    folder = (
        DATASET_DIR / "custom_test" / "ASL"
    )

    features = []
    labels = []

    for file in sorted(folder.glob("*/*.json")):

        try:

            data = json.loads(
                file.read_text(encoding="utf-8")
            )

            label = file.parent.name

            if label not in "ABCDEFGHIKLMNOPQRSTUVWXY":

                continue

            if data.get("split") != "TEST":

                continue

            if data.get("mirrored") is not False:

                continue

            width = float(data["frame_width"])
            height = float(data["frame_height"])

            if width <= 0 or height <= 0:

                continue

            hands = data["hands"]

            if len(hands) != 1:

                continue

            points = np.asarray(
                hands[0]["landmarks"],
                dtype=np.float32
            ).copy()

            if points.shape != (21, 3):

                continue

            if not np.isfinite(points).all():

                continue

            points[:, 0] *= width
            points[:, 1] *= height
            points[:, 2] *= width

            vector = extract_features([points])

            if vector is None:

                continue

            vector = np.asarray(
                vector,
                dtype=np.float32
            ).reshape(-1)

            if vector.shape != (126,):

                continue

            if not np.isfinite(vector).all():

                continue

            if not np.any(vector):

                continue

            features.append(vector)
            labels.append(label)

        except Exception as error:

            print("Skipped test sample:", error)

    return (
        np.asarray(features, dtype=np.float32),
        np.asarray(labels)
    )


def main():

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("IMPROVED RANDOM FOREST TRAINING")
    print("=" * 60)

    X, y = load_dataset(
        LANDMARK_DIR / "asl_landmarks.npz"
    )

    X_custom, y_custom = load_dataset(
        LANDMARK_DIR / "asl_custom_landmarks.npz"
    )

    print("Original samples:", len(X))
    print("Custom samples:", len(X_custom))

    counts = Counter(y_custom)

    print("\nCustom class distribution:")

    for label, count in sorted(counts.items()):

        print(label, ":", count)

    for label in ["A", "Y"]:

        if counts.get(label, 0) < MIN_CUSTOM_SAMPLES:

            print(
                f"\nSTOP: Collect at least "
                f"{MIN_CUSTOM_SAMPLES} samples of {label}"
            )

            return

    X_test_camera, y_test_camera = load_camera_test()

    test_counts = Counter(y_test_camera)

    print("\nCamera test samples:", len(y_test_camera))

    for label, count in sorted(test_counts.items()):

        print(label, ":", count)

    for label in ["A", "Y"]:

        if test_counts.get(label, 0) < 20:

            print(
                f"\nSTOP: Collect at least "
                f"20 separate TEST samples of {label}"
            )

            return

    if not set(y_custom).issubset(set(y)):

        raise ValueError("Unknown custom class")

    if not set(y_test_camera).issubset(set(y)):

        raise ValueError("Unknown test class")

    # Recreate original dataset split

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )
    )

    # Combine original and custom training data

    X_combined = np.concatenate(
        [X_train, X_custom],
        axis=0
    )

    y_combined = np.concatenate(
        [y_train, y_custom],
        axis=0
    )

    weights = np.concatenate(
        [
            np.ones(len(X_train)),
            np.full(len(X_custom), CUSTOM_WEIGHT)
        ]
    )

    print("\nCombined training samples:", len(X_combined))

    # Load original trusted local model

    original = joblib.load(
        MODEL_DIR / "asl_landmark_model.joblib"
    )

    original.n_jobs = 1
    original.verbose = 0

    # Train improved candidate

    improved = RandomForestClassifier(

        n_estimators=300,

        max_depth=30,

        min_samples_split=2,

        min_samples_leaf=1,

        class_weight="balanced",

        random_state=42,

        n_jobs=2,

        verbose=1

    )

    print("\nTraining improved model...")

    improved.fit(
        X_combined,
        y_combined,
        sample_weight=weights
    )

    improved.n_jobs = 1
    improved.verbose = 0

    # Compare on original held-out dataset

    old_predictions = original.predict(X_test)

    new_predictions = improved.predict(X_test)

    old_accuracy = accuracy_score(
        y_test, old_predictions
    )

    new_accuracy = accuracy_score(
        y_test, new_predictions
    )

    # Compare on independent camera samples

    old_camera_predictions = original.predict(
        X_test_camera
    )

    new_camera_predictions = improved.predict(
        X_test_camera
    )

    old_camera_accuracy = accuracy_score(
        y_test_camera,
        old_camera_predictions
    )

    new_camera_accuracy = accuracy_score(
        y_test_camera,
        new_camera_predictions
    )

    old_balanced = balanced_accuracy_score(
        y_test_camera,
        old_camera_predictions
    )

    new_balanced = balanced_accuracy_score(
        y_test_camera,
        new_camera_predictions
    )

    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)

    print("\nOriginal dataset test:")

    print(f"Original model: {old_accuracy*100:.2f}%")

    print(f"Improved model: {new_accuracy*100:.2f}%")

    print("\nCamera dataset test:")

    print(
        f"Original model: "
        f"{old_camera_accuracy*100:.2f}%"
    )

    print(
        f"Improved model: "
        f"{new_camera_accuracy*100:.2f}%"
    )

    print("\nCamera balanced accuracy:")

    print(f"Original: {old_balanced*100:.2f}%")

    print(f"Improved: {new_balanced*100:.2f}%")

    print("\nImproved camera classification report:")

    print(
        classification_report(
            y_test_camera,
            new_camera_predictions,
            zero_division=0
        )
    )

    # Save candidate separately

    model_path = (
        MODEL_DIR /
        "asl_landmark_improved.joblib"
    )

    joblib.dump(improved, model_path)

    labels_path = (
        MODEL_DIR /
        "asl_landmark_improved_labels.json"
    )

    labels_path.write_text(
        json.dumps(
            improved.classes_.tolist(),
            indent=2
        ),
        encoding="utf-8"
    )

    report = {

        "original_samples": len(X),

        "custom_samples": len(X_custom),

        "combined_training_samples": len(X_combined),

        "camera_test_samples": len(y_test_camera),

        "custom_sample_weight": CUSTOM_WEIGHT,

        "original_dataset_accuracy": (
            old_accuracy * 100
        ),

        "improved_dataset_accuracy": (
            new_accuracy * 100
        ),

        "original_camera_accuracy": (
            old_camera_accuracy * 100
        ),

        "improved_camera_accuracy": (
            new_camera_accuracy * 100
        ),

        "original_camera_balanced_accuracy": (
            old_balanced * 100
        ),

        "improved_camera_balanced_accuracy": (
            new_balanced * 100
        ),

        "original_camera_report": classification_report(
            y_test_camera,
            old_camera_predictions,
            output_dict=True,
            zero_division=0
        ),

        "improved_camera_report": classification_report(
            y_test_camera,
            new_camera_predictions,
            output_dict=True,
            zero_division=0
        )

    }

    report_path = (
        REPORT_DIR /
        "asl_landmark_improvement.json"
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nCandidate saved:", model_path)

    print("Report saved:", report_path)

    print("Original model preserved")

    print("=" * 60)
    print("TRAINING AND EVALUATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":

    main()
