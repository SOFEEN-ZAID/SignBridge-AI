
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import random
import argparse
import mediapipe as mp

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "dataset" / "raw"

PROCESSED_DIR = BASE_DIR / "dataset" / "processed"

EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}


def crop_hands(image, detector):

    height, width = image.shape[:2]

    rgb = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2RGB
    )

    result = detector.process(rgb)

    if not result.multi_hand_landmarks:
        return None

    points = []

    for hand in result.multi_hand_landmarks:

        for landmark in hand.landmark:

            points.append((

                int(landmark.x * width),

                int(landmark.y * height)

            ))

    # Match the live hand tracker and predictor
    # combined padding of approximately 40 pixels.

    margin = 40

    x1 = max(
        0, min(p[0] for p in points) - margin
    )

    y1 = max(
        0, min(p[1] for p in points) - margin
    )

    x2 = min(
        width, max(p[0] for p in points) + margin
    )

    y2 = min(
        height, max(p[1] for p in points) + margin
    )

    if x2 <= x1 or y2 <= y1:
        return None

    return image[y1:y2, x1:x2]


def prepare_dataset(language, max_images):

    source = RAW_DIR / language

    destination = PROCESSED_DIR / language

    if not source.exists():

        raise FileNotFoundError(source)

    classes = {}

    for folder in sorted(source.rglob("*")):

        if not folder.is_dir():
            continue

        label = folder.name.upper()

        if len(label) != 1:
            continue

        if label not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            continue

        if language == "ASL" and label in ["J", "Z"]:
            continue

        relative = folder.relative_to(source)

        if any(
            "test" in part.lower()
            for part in relative.parts
        ):
            continue

        images = [

            path for path in folder.iterdir()

            if path.is_file()
            and path.suffix.lower() in EXTENSIONS

        ]

        if images:

            classes.setdefault(
                label, []
            ).extend(images)

    if not classes:

        raise RuntimeError(
            "No alphabet classes found."
        )

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print(f"PREPARING {language} DATASET")
    print("=" * 50)

    total_saved = 0
    total_skipped = 0

    rng = random.Random(42)

    with mp.solutions.hands.Hands(

        static_image_mode=True,

        max_num_hands=2,

        model_complexity=1,

        min_detection_confidence=0.5

    ) as detector:

        for label, images in sorted(
            classes.items()
        ):

            images = sorted(set(images))

            rng.shuffle(images)

            output_folder = destination / label

            output_folder.mkdir(
                parents=True,
                exist_ok=True
            )

            saved = 0
            skipped = 0

            print(f"\nProcessing class {label}...")

            for index, path in enumerate(images):

                if max_images > 0 and saved >= max_images:
                    break

                output_path = (
                    output_folder
                    / f"{label}_{index:05d}.jpg"
                )

                if output_path.exists():

                    existing = cv2.imread(
                        str(output_path)
                    )

                    if existing is not None:

                        saved += 1
                        continue

                image = cv2.imread(str(path))

                if image is None:

                    skipped += 1
                    continue

                cropped = crop_hands(
                    image,
                    detector
                )

                if cropped is None:

                    skipped += 1
                    continue

                success = cv2.imwrite(
                    str(output_path),
                    cropped
                )

                if success:

                    saved += 1

                else:

                    skipped += 1

                if saved % 50 == 0 and success:

                    print(
                        f"{label}: {saved} images saved",
                        end="\r"
                    )

            total_saved += saved

            total_skipped += skipped

            print(
                f"\nClass {label}: "
                f"{saved} saved, "
                f"{skipped} skipped"
            )

    print("\n" + "=" * 50)

    print("DATASET PREPARATION COMPLETE")

    print("Language:", language)

    print("Classes found:", len(classes))

    print("Total processed images:", total_saved)

    print("Total skipped images:", total_skipped)

    print("Output folder:", destination)

    print("=" * 50)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--language",

        choices=["ASL", "ISL"],

        required=True

    )

    parser.add_argument(

        "--max-images",

        type=int,

        default=500

    )

    args = parser.parse_args()

    prepare_dataset(

        args.language,

        args.max_images

    )
