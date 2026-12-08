
import cv2
import hashlib
import shutil
import mediapipe as mp

from pathlib import Path
from prepare_dataset import crop_hands


BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = (
    BASE_DIR / "dataset" / "processed" / "ISL" / "I"
)

RAW_DIR = BASE_DIR / "dataset" / "raw" / "ISL"

BACKUP_DIR = (
    BASE_DIR / "dataset" / "backup" / "ISL" / "I"
)

EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}


def image_hash(image):

    return hashlib.sha256(
        image.tobytes()
    ).hexdigest()


def fix_dataset():

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("ISL DATASET REPAIR")
    print("=" * 50)

    seen = set()
    duplicates = []

    for path in sorted(PROCESSED_DIR.iterdir()):

        if path.suffix.lower() not in EXTENSIONS:
            continue

        image = cv2.imread(str(path))

        if image is None:
            continue

        fingerprint = image_hash(image)

        if fingerprint in seen:

            duplicates.append(path)

            print("Duplicate found:", path.name)

        else:

            seen.add(fingerprint)

    print("Unique images:", len(seen))
    print("Duplicates:", len(duplicates))

    if not duplicates:

        print("No duplicates found.")
        return

    candidates = []

    for folder in RAW_DIR.rglob("*"):

        if not folder.is_dir():
            continue

        if folder.name.upper() != "I":
            continue

        if any(
            "test" in part.lower()
            for part in folder.relative_to(RAW_DIR).parts
        ):
            continue

        for path in folder.iterdir():

            if (
                path.is_file()
                and path.suffix.lower() in EXTENSIONS
            ):

                candidates.append(path)

    print("Raw candidates:", len(candidates))

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    repaired = 0

    with mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        model_complexity=1,
        min_detection_confidence=0.5
    ) as detector:

        for path in sorted(candidates):

            if not duplicates:
                break

            image = cv2.imread(str(path))

            if image is None:
                continue

            cropped = crop_hands(
                image,
                detector
            )

            if cropped is None or cropped.size == 0:
                continue

            success, encoded = cv2.imencode(
                ".jpg",
                cropped
            )

            if not success:
                continue

            decoded = cv2.imdecode(
                encoded,
                cv2.IMREAD_COLOR
            )

            if decoded is None:
                continue

            fingerprint = image_hash(decoded)

            if fingerprint in seen:
                continue

            duplicate_path = duplicates[0]

            backup_path = (
                BACKUP_DIR / duplicate_path.name
            )

            if not backup_path.exists():

                shutil.copy2(
                    duplicate_path,
                    backup_path
                )

            temporary_path = duplicate_path.with_suffix(
                ".tmp"
            )

            temporary_path.write_bytes(
                encoded.tobytes()
            )

            temporary_path.replace(
                duplicate_path
            )

            duplicates.pop(0)

            seen.add(fingerprint)

            repaired += 1

            print(
                "Replaced:",
                duplicate_path.name
            )

    print("=" * 50)
    print("REPAIR SUMMARY")
    print("Replaced images:", repaired)
    print("Unique images:", len(seen))
    print("Remaining duplicates:", len(duplicates))
    print("Backup folder:", BACKUP_DIR)

    if len(seen) >= 500 and not duplicates:

        print("Dataset repair successful!")

    else:

        print("Additional unique images required.")

    print("=" * 50)


if __name__ == "__main__":

    fix_dataset()
