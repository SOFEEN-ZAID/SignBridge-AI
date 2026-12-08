
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import argparse
import json
import random
from pathlib import Path

import numpy as np
import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    ConfusionMatrixDisplay
)

from cnn_model import build_cnn
from preprocessing import (
    preprocess_image,
    VALID_EXTENSIONS
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

IMAGE_SIZE = 128
BATCH_SIZE = 16
SEED = 42

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

tf.keras.utils.set_random_seed(SEED)


def load_dataset(language, max_images):

    root = DATASET_DIR / language

    if not root.exists():
        raise FileNotFoundError(root)

    groups = {}
    rng = random.Random(SEED)

    for folder in sorted(root.rglob("*")):

        if not folder.is_dir():
            continue

        label = folder.name.upper()

        # Static alphabet recognition only
        if len(label) != 1 or not label.isalpha():
            continue

        if language == "ASL" and label in ["J", "Z"]:
            continue

        if any(
            "test" in part.lower()
            for part in folder.relative_to(root).parts
        ):
            continue

        files = [
            p for p in folder.iterdir()
            if p.is_file()
            and p.suffix.lower() in VALID_EXTENSIONS
        ]

        if files:
            groups.setdefault(label, []).extend(files)

    classes = sorted(groups)

    if len(classes) < 2:
        raise ValueError(
            "Not enough classes. Check dataset folders."
        )

    paths = []
    labels = []

    for index, label in enumerate(classes):

        files = sorted(set(groups[label]))
        rng.shuffle(files)

        if max_images > 0:
            files = files[:max_images]

        if len(files) < 10:
            raise ValueError(
                f"Not enough images for class {label}"
            )

        paths.extend(str(p) for p in files)
        labels.extend([index] * len(files))

        print(f"{label}: {len(files)} images")

    print("\nTotal classes:", len(classes))
    print("Total images:", len(paths))

    return paths, labels, classes


def decode_image(path, label):

    def read_image(value):

        filename = value.numpy().decode("utf-8")

        image = preprocess_image(filename)

        if image is None:
            raise ValueError(
                f"Cannot read image: {filename}"
            )

        return image.astype(np.float32)

    image = tf.py_function(
        read_image,
        [path],
        Tout=tf.float32
    )

    image.set_shape(
        (IMAGE_SIZE, IMAGE_SIZE, 3)
    )

    return image, label


def make_dataset(paths, labels, training=False):

    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, labels)
    )

    if training:
        dataset = dataset.shuffle(
            min(len(paths), 4096),
            seed=SEED
        )

    dataset = dataset.map(
        decode_image,
        num_parallel_calls=2
    )

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(1)

    return dataset


def save_graphs(history, language):

    values = history.history

    fig, axes = plt.subplots(
        1, 2, figsize=(12, 5)
    )

    axes[0].plot(
        values["accuracy"], label="Training"
    )

    axes[0].plot(
        values["val_accuracy"], label="Validation"
    )

    axes[0].set_title("Model Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()
    axes[0].grid(True)

    axes[1].plot(
        values["loss"], label="Training"
    )

    axes[1].plot(
        values["val_loss"], label="Validation"
    )

    axes[1].set_title("Model Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()
    axes[1].grid(True)

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / f"{language.lower()}_training.png",
        dpi=150
    )

    plt.close(fig)


def train(language, epochs, max_images):

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print(f"TRAINING {language} CNN MODEL")
    print("=" * 50)

    paths, labels, classes = load_dataset(
        language, max_images
    )

    train_paths, temp_paths, train_labels, temp_labels = (
        train_test_split(
            paths,
            labels,
            test_size=0.30,
            random_state=SEED,
            stratify=labels
        )
    )

    val_paths, test_paths, val_labels, test_labels = (
        train_test_split(
            temp_paths,
            temp_labels,
            test_size=0.50,
            random_state=SEED,
            stratify=temp_labels
        )
    )

    print("\nTraining:", len(train_paths))
    print("Validation:", len(val_paths))
    print("Testing:", len(test_paths))

    train_ds = make_dataset(
        train_paths, train_labels, True
    )

    val_ds = make_dataset(
        val_paths, val_labels
    )

    test_ds = make_dataset(
        test_paths, test_labels
    )

    model = build_cnn(
        num_classes=len(classes),
        image_size=IMAGE_SIZE
    )

    model.summary()

    name = language.lower()

    model_path = MODEL_DIR / f"{name}_model.keras"

    callbacks = [

        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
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
            patience=2,
            min_lr=0.000001
        ),

        tf.keras.callbacks.CSVLogger(
            str(
                REPORT_DIR /
                f"{name}_training_log.csv"
            )
        )
    ]

    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        callbacks=callbacks
    )

    model = tf.keras.models.load_model(
        model_path
    )

    loss, accuracy = model.evaluate(
        test_ds
    )

    predictions = model.predict(test_ds)

    predicted_labels = np.argmax(
        predictions, axis=1
    )

    report = classification_report(
        test_labels,
        predicted_labels,
        labels=list(range(len(classes))),
        target_names=classes,
        zero_division=0,
        output_dict=True
    )

    with open(
        MODEL_DIR / f"{name}_labels.json",
        "w"
    ) as file:
        json.dump(classes, file, indent=4)

    with open(
        REPORT_DIR / f"{name}_evaluation.json",
        "w"
    ) as file:
        json.dump(
            {
                "language": language,
                "classes": classes,
                "test_accuracy": float(accuracy),
                "test_loss": float(loss),
                "classification_report": report
            },
            file,
            indent=4
        )

    save_graphs(history, language)

    fig, ax = plt.subplots(
        figsize=(15, 15)
    )

    ConfusionMatrixDisplay.from_predictions(
        test_labels,
        predicted_labels,
        labels=list(range(len(classes))),
        display_labels=classes,
        cmap="Blues",
        ax=ax,
        xticks_rotation=90
    )

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / f"{name}_confusion_matrix.png",
        dpi=150
    )

    plt.close(fig)

    print("\n" + "=" * 50)
    print("TRAINING COMPLETED")
    print(f"Language: {language}")
    print(f"Test accuracy: {accuracy * 100:.2f}%")
    print(f"Model saved: {model_path}")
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
        default=15
    )

    parser.add_argument(
        "--max-images",
        type=int,
        default=500
    )

    args = parser.parse_args()

    train(
        args.language,
        args.epochs,
        args.max_images
    )
