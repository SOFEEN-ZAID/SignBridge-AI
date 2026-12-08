
import argparse
import json
import joblib
import numpy as np

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    ConfusionMatrixDisplay
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset" / "landmarks"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

SEED = 42


def train_model(language):

    name = language.lower()

    dataset_path = (
        DATASET_DIR / f"{name}_landmarks.npz"
    )

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {dataset_path}"
        )

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("RANDOM FOREST LANDMARK TRAINING")
    print("Language:", language)
    print("=" * 60)

    with np.load(
        dataset_path,
        allow_pickle=False
    ) as data:

        X = data["X"]
        y = data["y"]

    if X.ndim != 2 or X.shape[1] != 126:
        raise ValueError("Invalid feature shape")

    if len(X) != len(y):
        raise ValueError("Feature and label count mismatch")

    if not np.isfinite(X).all():
        raise ValueError("Invalid landmark values")

    classes, counts = np.unique(
        y,
        return_counts=True
    )

    expected = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    if language == "ASL":
        expected.remove("J")
        expected.remove("Z")

    if set(classes) != set(expected):
        raise ValueError("Missing or unexpected classes")

    if counts.min() < 30:
        raise ValueError(
            "At least 30 samples per class required"
        )

    print("\nTotal samples:", len(X))
    print("Feature shape:", X.shape)
    print("Total classes:", len(classes))

    print("\nCLASS DISTRIBUTION")

    for label, count in zip(classes, counts):
        print(f"{label}: {count}")

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=SEED,
            stratify=y
        )
    )

    print("\nTraining samples:", len(X_train))
    print("Testing samples:", len(X_test))

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=30,
        min_samples_split=2,
        min_samples_leaf=1,
        class_weight="balanced",
        random_state=SEED,
        n_jobs=2,
        verbose=1
    )

    print("\nTraining Random Forest model...")

    model.fit(X_train, y_train)

    print("\nEvaluating model...")

    predictions = model.predict(X_test)

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    balanced_accuracy = balanced_accuracy_score(
        y_test,
        predictions
    )

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0
    )

    print("\nCLASSIFICATION REPORT")

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    model_path = (
        MODEL_DIR /
        f"{name}_landmark_model.joblib"
    )

    joblib.dump(model, model_path)

    labels_path = (
        MODEL_DIR /
        f"{name}_landmark_labels.json"
    )

    with open(labels_path, "w") as file:
        json.dump(
            model.classes_.tolist(),
            file,
            indent=4
        )

    evaluation = {
        "language": language,
        "algorithm": "Random Forest",
        "feature_count": 126,
        "total_samples": int(len(X)),
        "training_samples": int(len(X_train)),
        "testing_samples": int(len(X_test)),
        "test_accuracy": float(accuracy),
        "balanced_accuracy": float(
            balanced_accuracy
        ),
        "split_type": "stratified image-level",
        "classes": classes.tolist(),
        "classification_report": report
    }

    report_path = (
        REPORT_DIR /
        f"{name}_landmark_evaluation.json"
    )

    with open(report_path, "w") as file:
        json.dump(
            evaluation,
            file,
            indent=4
        )

    fig, ax = plt.subplots(
        figsize=(14, 12)
    )

    ConfusionMatrixDisplay.from_predictions(
        y_test,
        predictions,
        labels=classes,
        cmap="Blues",
        xticks_rotation=90,
        ax=ax,
        colorbar=False
    )

    ax.set_title(
        f"{language} Landmark Confusion Matrix"
    )

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR /
        f"{name}_landmark_confusion_matrix.png",
        dpi=150
    )

    plt.close(fig)

    print("\n" + "=" * 60)
    print("TRAINING COMPLETED")
    print("Language:", language)

    print(
        f"Test accuracy: "
        f"{accuracy * 100:.2f}%"
    )

    print(
        f"Balanced accuracy: "
        f"{balanced_accuracy * 100:.2f}%"
    )

    print("Model saved:", model_path)
    print("Labels saved:", labels_path)
    print("Report saved:", report_path)
    print("=" * 60)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--language",
        required=True,
        choices=["ASL", "ISL"]
    )

    args = parser.parse_args()

    train_model(args.language)
