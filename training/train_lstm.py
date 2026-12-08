
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import argparse
import json

import numpy as np
import tensorflow as tf

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.model_selection import train_test_split

from sklearn.metrics import classification_report

from lstm_model import build_lstm


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset" / "dynamic"

MODEL_DIR = BASE_DIR / "models"

REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)

REPORT_DIR.mkdir(exist_ok=True)

SEQUENCE_LENGTH = 30

FEATURES = 126

SEED = 42

MIN_SAMPLES = 30

tf.keras.utils.set_random_seed(SEED)


def load_dataset(language):

    root = DATASET_DIR / language

    if not root.exists():

        raise FileNotFoundError(root)

    sequences = []

    labels = []

    classes = []

    for folder in sorted(root.iterdir()):

        if not folder.is_dir():
            continue

        label = folder.name.upper()

        if label == "TEST":
            continue

        valid_sequences = []

        for path in sorted(folder.glob("*.npy")):

            try:

                sequence = np.load(
                    path,
                    allow_pickle=False
                )

                if sequence.shape != (
                    SEQUENCE_LENGTH,
                    FEATURES
                ):
                    continue

                if not np.isfinite(sequence).all():
                    continue

                if not np.any(sequence):
                    continue

                valid_sequences.append(
                    sequence.astype(np.float32)
                )

            except (ValueError, OSError):

                continue

        print(
            f"{label}: "
            f"{len(valid_sequences)} valid samples"
        )

        if len(valid_sequences) < MIN_SAMPLES:

            print(
                f"Skipping {label}: "
                "insufficient samples"
            )

            continue

        class_index = len(classes)

        classes.append(label)

        sequences.extend(valid_sequences)

        labels.extend(
            [class_index] * len(valid_sequences)
        )

    if len(classes) < 2:

        raise RuntimeError(
            "At least two classes with "
            "30 valid sequences each are required."
        )

    return (

        np.asarray(
            sequences,
            dtype=np.float32
        ),

        np.asarray(
            labels,
            dtype=np.int32
        ),

        classes

    )


def train(language, epochs):

    print("=" * 50)

    print("SIGNBRIDGE AI PRO")

    print("DYNAMIC LSTM TRAINING")

    print("Language:", language)

    print("=" * 50)

    X, y, classes = load_dataset(language)

    X_train, X_temp, y_train, y_temp = (
        train_test_split(

            X,
            y,
            test_size=0.30,
            random_state=SEED,
            stratify=y

        )
    )

    X_val, X_test, y_val, y_test = (
        train_test_split(

            X_temp,
            y_temp,
            test_size=0.50,
            random_state=SEED,
            stratify=y_temp

        )
    )

    print("Classes:", classes)

    print("Training samples:", len(X_train))

    print("Validation samples:", len(X_val))

    print("Testing samples:", len(X_test))

    model = build_lstm(

        num_classes=len(classes),

        sequence_length=SEQUENCE_LENGTH,

        features=FEATURES

    )

    model.summary()

    name = language.lower()

    model_path = (
        MODEL_DIR / f"{name}_lstm.keras"
    )

    callbacks = [

        tf.keras.callbacks.EarlyStopping(

            monitor="val_loss",

            patience=7,

            restore_best_weights=True

        ),

        tf.keras.callbacks.ModelCheckpoint(

            str(model_path),

            monitor="val_loss",

            save_best_only=True

        ),

        tf.keras.callbacks.ReduceLROnPlateau(

            monitor="val_loss",

            factor=0.5,

            patience=3,

            min_lr=0.000001

        ),

        tf.keras.callbacks.CSVLogger(

            str(
                REPORT_DIR
                / f"{name}_lstm_training.csv"
            )

        )

    ]

    history = model.fit(

        X_train,

        y_train,

        validation_data=(X_val, y_val),

        epochs=epochs,

        batch_size=16,

        callbacks=callbacks,

        verbose=1

    )

    model = tf.keras.models.load_model(
        str(model_path)
    )

    loss, accuracy = model.evaluate(

        X_test,

        y_test,

        verbose=0

    )

    predictions = model.predict(
        X_test,
        verbose=0
    )

    predicted_labels = np.argmax(

        predictions,

        axis=1

    )

    report = classification_report(

        y_test,

        predicted_labels,

        labels=list(range(len(classes))),

        target_names=classes,

        output_dict=True,

        zero_division=0

    )

    labels_path = (

        MODEL_DIR
        / f"{name}_lstm_labels.json"

    )

    with open(
        labels_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            classes,
            file,
            indent=4
        )

    evaluation = {

        "language": language,

        "classes": classes,

        "total_samples": len(X),

        "test_accuracy": float(accuracy),

        "test_loss": float(loss),

        "classification_report": report

    }

    with open(

        REPORT_DIR
        / f"{name}_lstm_evaluation.json",

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(
            evaluation,
            file,
            indent=4
        )

    plt.figure(figsize=(10, 5))

    plt.plot(

        history.history["accuracy"],

        label="Training Accuracy"

    )

    plt.plot(

        history.history["val_accuracy"],

        label="Validation Accuracy"

    )

    plt.title(
        f"{language} LSTM Training"
    )

    plt.xlabel("Epoch")

    plt.ylabel("Accuracy")

    plt.legend()

    plt.tight_layout()

    plt.savefig(

        REPORT_DIR
        / f"{name}_lstm_accuracy.png"

    )

    plt.close()

    print("\n" + "=" * 50)

    print("LSTM TRAINING COMPLETED")

    print(f"Test accuracy: {accuracy * 100:.2f}%")

    print("Model saved:", model_path)

    print("Labels saved:", labels_path)

    print("=" * 50)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--language",

        choices=["ASL", "ISL"],

        required=True

    )

    parser.add_argument(

        "--epochs",

        type=int,

        default=30

    )

    args = parser.parse_args()

    train(
        args.language,
        args.epochs
    )
