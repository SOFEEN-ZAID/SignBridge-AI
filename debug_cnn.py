
import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import json
import random
import cv2
import numpy as np
import tensorflow as tf

from pathlib import Path
from training.preprocessing import prepare_prediction

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "asl_model.keras"
LABEL_PATH = BASE_DIR / "models" / "asl_labels.json"
DATASET_PATH = BASE_DIR / "dataset" / "processed" / "ASL"

print("=" * 60)
print("SIGNBRIDGE AI PRO - CNN DIAGNOSTICS")
print("=" * 60)

model = tf.keras.models.load_model(
    MODEL_PATH,
    compile=False
)

with open(LABEL_PATH, "r") as file:
    labels = json.load(file)

print("\nModel loaded successfully")
print("Model input:", model.input_shape)
print("Model output:", model.output_shape)
print("Labels:", labels)

random.seed(42)

total = 0
correct = 0

for letter in ["A", "B", "C", "P"]:

    folder = DATASET_PATH / letter

    images = [
        path for path in folder.iterdir()
        if path.suffix.lower() in [
            ".jpg", ".jpeg", ".png", ".bmp", ".webp"
        ]
    ] if folder.exists() else []

    if not images:
        print(f"No images found for {letter}")
        continue

    samples = random.sample(
        images,
        min(5, len(images))
    )

    print("\n" + "=" * 50)
    print("TESTING LETTER:", letter)
    print("=" * 50)

    for image_path in samples:

        image = cv2.imread(str(image_path))

        if image is None:
            continue

        input_data = prepare_prediction(image)

        if input_data is None:
            continue

        prediction = model(
            input_data,
            training=False
        ).numpy()[0]

        index = int(np.argmax(prediction))

        predicted_letter = labels[index]
        confidence = float(prediction[index]) * 100

        total += 1

        if predicted_letter == letter:
            correct += 1
            status = "CORRECT"
        else:
            status = "INCORRECT"

        print(
            f"Actual: {letter} | "
            f"Predicted: {predicted_letter} | "
            f"Confidence: {confidence:.2f}% | "
            f"{status}"
        )

        top3 = np.argsort(prediction)[-3:][::-1]

        print("Top 3:", [
            (
                labels[int(i)],
                round(float(prediction[i]) * 100, 2)
            )
            for i in top3
        ])

print("\n" + "=" * 60)
print("DIAGNOSTIC RESULTS")
print("=" * 60)

print("Total images:", total)
print("Correct predictions:", correct)
print("Incorrect predictions:", total - correct)

if total > 0:
    print(
        f"Diagnostic accuracy: "
        f"{correct / total * 100:.2f}%"
    )

print("=" * 60)
