
import json
import numpy as np

from pathlib import Path
from datetime import datetime

from core.hybrid_engine import HybridEngine
from core.sentence_builder import SentenceBuilder
from core.database import Database


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

results = []


def check(name, condition):

    passed = bool(condition)

    results.append({
        "test": name,
        "passed": passed
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")


def main():

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("DAY 2 FINAL SYSTEM TEST")
    print("=" * 60)

    # Test model files

    print("\n1. MODEL FILE TESTING")

    required_files = [

        "asl_model.keras",
        "isl_model.keras",
        "asl_landmark_model.joblib",
        "isl_landmark_model.joblib",
        "asl_landmark_improved.joblib",
        "asl_landmark_improved_labels.json"

    ]

    for filename in required_files:

        check(
            filename,
            (MODEL_DIR / filename).is_file()
        )

    # Test hybrid engine

    print("\n2. HYBRID ENGINE TESTING")

    engine = HybridEngine()

    for language in ["ASL", "ISL"]:

        engine.set_language(language)

        check(
            f"{language} language switching",
            engine.language == language
        )

        for mode in ["STATIC", "LANDMARK"]:

            engine.set_mode(mode)

            check(
                f"{language} {mode} model ready",
                engine.is_ready()
            )

            result = engine.predict(None, [])

            check(
                f"{language} {mode} rejects empty input",
                not result.get("accepted", False)
            )

    # Test LSTM mode switching

    print("\n3. DYNAMIC ENGINE TESTING")

    engine.set_mode("DYNAMIC")

    check(
        "LSTM mode switching",
        engine.mode == "DYNAMIC"
    )

    print(
        "LSTM trained:",
        engine.is_ready()
    )

    print(
        "LSTM training is scheduled for Day 3"
    )

    # Test sentence builder

    print("\n4. SENTENCE BUILDER TESTING")

    builder = SentenceBuilder()

    builder.add_sign("H")
    builder.add_sign("I")

    check(
        "Letter insertion",
        builder.get_text() == "HI"
    )

    builder.add_space()
    builder.add_sign("A")

    check(
        "Space insertion",
        builder.get_text() == "HI A"
    )

    builder.backspace()

    check(
        "Backspace",
        builder.get_text() == "HI "
    )

    builder.clear()

    check(
        "Clear sentence",
        builder.get_text() == ""
    )

    # Test database connection

    print("\n5. DATABASE TESTING")

    database = Database()

    statistics = database.get_statistics()

    check(
        "Database connection",
        isinstance(statistics, dict)
    )

    # Test custom dataset

    print("\n6. CUSTOM DATASET TESTING")

    custom_path = (
        BASE_DIR /
        "dataset" /
        "landmarks" /
        "asl_custom_landmarks.npz"
    )

    check(
        "Custom dataset exists",
        custom_path.exists()
    )

    if custom_path.exists():

        with np.load(
            custom_path,
            allow_pickle=False
        ) as data:

            X = data["X"]
            y = data["y"]

        check(
            "400 custom training samples",
            len(X) == 400
        )

        check(
            "126 landmark features",
            X.ndim == 2 and X.shape[1] == 126
        )

        check(
            "Valid numerical features",
            np.isfinite(X).all()
        )

        check(
            "8 custom sign classes",
            len(set(y)) == 8
        )

    # Check evaluation report

    print("\n7. MODEL EVALUATION")

    report_path = (
        REPORT_DIR /
        "asl_landmark_improvement.json"
    )

    check(
        "Improvement report exists",
        report_path.exists()
    )

    if report_path.exists():

        report = json.loads(
            report_path.read_text(
                encoding="utf-8"
            )
        )

        old_accuracy = report[
            "original_camera_accuracy"
        ]

        new_accuracy = report[
            "improved_camera_accuracy"
        ]

        print(
            f"Original camera accuracy: "
            f"{old_accuracy:.2f}%"
        )

        print(
            f"Improved camera accuracy: "
            f"{new_accuracy:.2f}%"
        )

        check(
            "Camera accuracy improved",
            new_accuracy > old_accuracy
        )

    # Final results

    passed = sum(
        item["passed"]
        for item in results
    )

    failed = len(results) - passed

    summary = {

        "project": "SignBridge AI Pro",

        "development_day": 2,

        "timestamp": datetime.now().isoformat(),

        "total_tests": len(results),

        "passed": passed,

        "failed": failed,

        "results": results

    }

    output_path = (
        REPORT_DIR /
        "day2_final_test.json"
    )

    output_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("FINAL DAY 2 RESULTS")
    print("=" * 60)

    print("Total tests:", len(results))
    print("Passed:", passed)
    print("Failed:", failed)

    print("Report saved:", output_path)

    if failed == 0:

        print("ALL DAY 2 AUTOMATED TESTS PASSED")
        print("READY FOR DAY 3")

    else:

        print("SOME TESTS NEED ATTENTION")

    print("=" * 60)


if __name__ == "__main__":

    main()
