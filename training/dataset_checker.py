
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset" / "raw"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def check_dataset(language):

    root = DATASET_DIR / language

    print("\n" + "=" * 50)
    print(f"{language} DATASET VERIFICATION")
    print("=" * 50)

    if not root.exists():
        print("Dataset folder not found!")
        return

    classes = defaultdict(int)

    for path in root.rglob("*"):

        if not path.is_file():
            continue

        if path.suffix.lower() not in EXTENSIONS:
            continue

        relative = path.relative_to(root)

        if any("test" in p.lower() for p in relative.parts[:-1]):
            continue

        label = path.parent.name.upper()

        classes[label] += 1

    if not classes:
        print("No training images found!")
        return

    total = sum(classes.values())

    for label, count in sorted(classes.items()):
        print(f"Class {label}: {count} images")

    print("-" * 50)
    print("Total classes:", len(classes))
    print("Total images:", total)

    print("Smallest class:", min(classes.values()))
    print("Largest class:", max(classes.values()))

    static_classes = [
        label for label in classes
        if len(label) == 1 and label in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        and not (language == "ASL" and label in ["J", "Z"])
    ]

    print("Static alphabet classes:", len(static_classes))

    print("Dataset scan completed!")


if __name__ == "__main__":

    print("SIGNBRIDGE AI PRO")
    print("DATASET VERIFICATION ENGINE")

    check_dataset("ASL")
    check_dataset("ISL")
