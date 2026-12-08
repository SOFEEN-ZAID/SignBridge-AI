
import cv2
import json
import string
import hashlib
import argparse

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset" / "processed"

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

TARGET_IMAGES = 500

EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}


def validate_dataset(language):

    root = DATASET_DIR / language

    expected_classes = list(
        string.ascii_uppercase
    )

    if language == "ASL":

        expected_classes.remove("J")
        expected_classes.remove("Z")

    print("\n" + "=" * 55)
    print("SIGNBRIDGE AI PRO")
    print(f"{language} PROCESSED DATASET VALIDATION")
    print("=" * 55)

    total_valid = 0
    total_corrupted = 0
    total_duplicates = 0

    missing_classes = []
    insufficient_classes = []
    class_results = {}

    for label in expected_classes:

        folder = root / label

        if not folder.exists():

            missing_classes.append(label)

            print(f"Class {label}: MISSING")

            continue

        valid = 0
        corrupted = 0
        duplicates = 0

        hashes = set()

        images = sorted([

            path for path in folder.iterdir()

            if path.is_file()
            and path.suffix.lower() in EXTENSIONS

        ])

        for path in images:

            image = cv2.imread(str(path))

            if image is None or image.size == 0:

                corrupted += 1

                continue

            image_hash = hashlib.sha256(

                image.tobytes()

            ).hexdigest()

            if image_hash in hashes:

                duplicates += 1

                continue

            hashes.add(image_hash)

            valid += 1

        total_valid += valid

        total_corrupted += corrupted

        total_duplicates += duplicates

        if valid < TARGET_IMAGES:

            insufficient_classes.append(label)

        class_results[label] = {

            "valid": valid,

            "corrupted": corrupted,

            "duplicates": duplicates

        }

        print(

            f"Class {label}: "
            f"{valid} valid | "
            f"{corrupted} corrupted | "
            f"{duplicates} duplicates"

        )

    ready = (

        not missing_classes

        and not insufficient_classes

        and total_corrupted == 0

        and total_duplicates == 0

    )

    report = {

        "language": language,

        "expected_classes": len(expected_classes),

        "available_classes": len(class_results),

        "target_images_per_class": TARGET_IMAGES,

        "total_valid_images": total_valid,

        "corrupted_images": total_corrupted,

        "duplicate_images": total_duplicates,

        "missing_classes": missing_classes,

        "insufficient_classes": insufficient_classes,

        "class_results": class_results,

        "ready_for_training": ready

    }

    report_path = (

        REPORT_DIR
        / f"{language.lower()}_dataset_validation.json"

    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    print("\n" + "=" * 55)

    print("VALIDATION SUMMARY")

    print("Expected classes:", len(expected_classes))

    print("Available classes:", len(class_results))

    print("Valid images:", total_valid)

    print("Corrupted images:", total_corrupted)

    print("Duplicate images:", total_duplicates)

    print("Missing classes:", missing_classes)

    print("Insufficient classes:", insufficient_classes)

    print("Ready for training:", ready)

    print("Report saved:", report_path)

    print("=" * 55)

    return ready


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--language",

        choices=["ASL", "ISL", "ALL"],

        default="ALL"

    )

    args = parser.parse_args()

    if args.language == "ALL":

        asl_ready = validate_dataset("ASL")

        isl_ready = validate_dataset("ISL")

        print(
            "\nBoth datasets ready:",
            asl_ready and isl_ready
        )

    else:

        validate_dataset(args.language)
