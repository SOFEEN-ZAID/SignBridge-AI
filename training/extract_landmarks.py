
import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import mediapipe as mp
import numpy as np
import argparse
import random

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset" / "processed"
OUTPUT_DIR = BASE_DIR / "dataset" / "landmarks"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}


def extract_features(hands):

    features = np.zeros(126, dtype=np.float32)

    if not hands:
        return None

    hands = sorted(
        hands,
        key=lambda points: points[0][0]
    )[:2]

    all_points = np.concatenate(hands, axis=0)

    center = all_points.mean(axis=0)

    scale = np.max(
        np.linalg.norm(
            all_points[:, :2] - center[:2],
            axis=1
        )
    )

    if scale < 1e-6:
        return None

    for index, points in enumerate(hands):

        normalized = (points - center) / scale

        start = index * 63

        features[start:start + 63] = (
            normalized.flatten()
        )

    if not np.isfinite(features).all():
        return None

    return features


def extract_dataset(language, max_images):

    dataset_path = DATASET_DIR / language

    if not dataset_path.exists():
        print("Dataset folder not found:", dataset_path)
        return

    features_list = []
    labels_list = []

    total_success = 0
    total_failed = 0

    rng = random.Random(42)

    folders = sorted([
        folder for folder in dataset_path.iterdir()
        if folder.is_dir()
        and len(folder.name) == 1
        and folder.name in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        and not (
            language == "ASL"
            and folder.name in ["J", "Z"]
        )
    ])

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("LANDMARK DATASET EXTRACTION")
    print("Language:", language)
    print("Classes:", len(folders))
    print("=" * 60)

    with mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        model_complexity=1,
        min_detection_confidence=0.5
    ) as detector:

        for folder in folders:

            label = folder.name

            images = sorted([
                path for path in folder.iterdir()
                if path.suffix.lower() in EXTENSIONS
            ])

            rng.shuffle(images)

            saved = 0
            failed = 0

            for image_path in images:

                if saved >= max_images:
                    break

                image = cv2.imread(str(image_path))

                if image is None:
                    failed += 1
                    continue

                height, width = image.shape[:2]

                rgb = cv2.cvtColor(
                    image,
                    cv2.COLOR_BGR2RGB
                )

                result = detector.process(rgb)

                if not result.multi_hand_landmarks:
                    failed += 1
                    continue

                hands = []

                for hand in result.multi_hand_landmarks:

                    points = np.array([
                        [
                            lm.x * width,
                            lm.y * height,
                            lm.z * width
                        ]
                        for lm in hand.landmark
                    ], dtype=np.float32)

                    hands.append(points)

                features = extract_features(hands)

                if features is None:
                    failed += 1
                    continue

                features_list.append(features)
                labels_list.append(label)

                saved += 1

            total_success += saved
            total_failed += failed

            print(
                f"Letter {label}: "
                f"Extracted {saved} | "
                f"Skipped {failed}",
                flush=True
            )

    if not features_list:
        print("ERROR: No landmarks extracted.")
        return

    X = np.asarray(
        features_list,
        dtype=np.float32
    )

    y = np.asarray(labels_list)

    output_path = (
        OUTPUT_DIR /
        f"{language.lower()}_landmarks.npz"
    )

    np.savez_compressed(
        output_path,
        X=X,
        y=y
    )

    print("\n" + "=" * 60)
    print("EXTRACTION COMPLETED")
    print("Language:", language)
    print("Successful samples:", total_success)
    print("Skipped images:", total_failed)
    print("Feature shape:", X.shape)
    print("Classes:", np.unique(y).tolist())
    print("Saved to:", output_path)
    print("=" * 60)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--language",
        required=True,
        choices=["ASL", "ISL"]
    )

    parser.add_argument(
        "--max-images",
        type=int,
        default=500
    )

    args = parser.parse_args()

    if args.max_images < 1:
        parser.error("--max-images must be positive")

    extract_dataset(
        args.language,
        args.max_images
    )
