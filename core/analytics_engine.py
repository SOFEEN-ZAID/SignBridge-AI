
import csv
import json
import math

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path
from datetime import datetime

from core.database import Database


BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = BASE_DIR / "reports" / "analytics"

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


class AnalyticsEngine:

    def __init__(self):

        self.database = Database()


    def get_overview(self):

        return self.database.get_statistics()


    def get_language_analytics(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Language must be ASL or ISL."
            )

        sentences = self.database.get_sentences(
            language=language,
            limit=1000
        )

        sessions = [
    session
    for session in self.database.get_sessions(limit=1000)
    if session.get("language") == language
]

        progress = self.database.get_learning_progress(
            language
        )

        attempts = sum(

            item.get("attempts", 0)

            for item in progress

        )

        correct = sum(

            item.get("correct", 0)

            for item in progress

        )

        recognized_signs = sum(

            item.get("recognized_signs", 0)

            for item in sessions

        )

        duration = sum(

            item.get("duration", 0)

            for item in sessions

        )

        confidence_sum = sum(

            item.get("average_confidence", 0)

            * item.get("recognized_signs", 0)

            for item in sessions

        )

        average_confidence = (

            confidence_sum / recognized_signs

            if recognized_signs else 0

        )

        learning_accuracy = (

            correct / attempts * 100

            if attempts else 0

        )

        return {

            "language": language,

            "total_sentences": len(sentences),

            "total_sessions": len(sessions),

            "recognized_signs": recognized_signs,

            "total_duration_seconds":
                round(duration, 2),

            "average_confidence":
                round(average_confidence, 2),

            "learning_attempts": attempts,

            "correct_attempts": correct,

            "incorrect_attempts":
                attempts - correct,

            "learning_accuracy":
                round(learning_accuracy, 2),

            "alphabet_progress": progress,

            "history_limit": 1000

        }


    def get_alphabet_mastery(self, language):

        progress = (
            self.database.get_learning_progress(
                language
            )
        )

        mastery = []

        for item in progress:

            attempts = item.get(
                "attempts", 0
            )

            correct = item.get(
                "correct", 0
            )

            accuracy = (

                correct / attempts * 100

                if attempts else 0

            )

            if attempts < 3:

                level = "Insufficient practice"

            elif accuracy >= 90:

                level = "Strong"

            elif accuracy >= 70:

                level = "Improving"

            else:

                level = "Needs practice"

            mastery.append({

                "sign": item["sign"],

                "attempts": attempts,

                "correct": correct,

                "accuracy": round(accuracy, 2),

                "level": level

            })

        return sorted(

            mastery,

            key=lambda item: item["sign"]

        )


    def generate_mastery_chart(self, language):

        mastery = self.get_alphabet_mastery(
            language
        )

        if not mastery:

            print(
                f"No {language} learning data yet."
            )

            return None

        signs = [

            item["sign"]

            for item in mastery

        ]

        accuracy = [

            item["accuracy"]

            for item in mastery

        ]

        colors = []

        for item in mastery:

            if item["attempts"] < 3:

                colors.append("#94a3b8")

            elif item["accuracy"] >= 90:

                colors.append("#22c55e")

            elif item["accuracy"] >= 70:

                colors.append("#eab308")

            else:

                colors.append("#ef4444")

        plt.figure(figsize=(12, 6))

        plt.bar(
            signs,
            accuracy,
            color=colors
        )

        plt.title(
            f"{language} Alphabet Practice Performance"
        )

        plt.xlabel("Alphabet")

        plt.ylabel("Model Agreement (%)")

        plt.ylim(0, 110)

        plt.grid(
            axis="y",
            alpha=0.2
        )

        for index, value in enumerate(accuracy):

            plt.text(

                index,

                value + 2,

                f"{value:.0f}%",

                ha="center",

                fontsize=8

            )

        plt.tight_layout()

        path = (

            REPORT_DIR

            / f"{language.lower()}_mastery.png"

        )

        plt.savefig(
            path,
            dpi=150
        )

        plt.close()

        return str(path)


    def generate_language_chart(self):

        asl = self.get_language_analytics(
            "ASL"
        )

        isl = self.get_language_analytics(
            "ISL"
        )

        languages = ["ASL", "ISL"]

        attempts = [

            asl["learning_attempts"],

            isl["learning_attempts"]

        ]

        plt.figure(figsize=(8, 5))

        plt.bar(

            languages,

            attempts,

            color=["#2563eb", "#16a34a"]

        )

        plt.title(
            "ASL vs ISL Practice Activity"
        )

        plt.ylabel("Practice Attempts")

        plt.tight_layout()

        path = (

            REPORT_DIR

            / "language_comparison.png"

        )

        plt.savefig(
            path,
            dpi=150
        )

        plt.close()

        return str(path)


    def export_csv(self, language):

        mastery = self.get_alphabet_mastery(
            language
        )

        path = (

            REPORT_DIR

            / f"{language.lower()}_learning_report.csv"

        )

        fields = [

            "sign",

            "attempts",

            "correct",

            "accuracy",

            "level"

        ]

        with open(

            path,

            "w",

            newline="",

            encoding="utf-8"

        ) as file:

            writer = csv.DictWriter(

                file,

                fieldnames=fields

            )

            writer.writeheader()

            writer.writerows(mastery)

        return str(path)


    def export_json(self):

        report = {

            "project": "SignBridge AI Pro",

            "generated_at":
                datetime.now().isoformat(),

            "overview":
                self.get_overview(),

            "ASL":
                self.get_language_analytics("ASL"),

            "ISL":
                self.get_language_analytics("ISL")

        }

        path = (

            REPORT_DIR

            / "complete_analytics.json"

        )

        with open(

            path,

            "w",

            encoding="utf-8"

        ) as file:

            json.dump(

                report,

                file,

                indent=4

            )

        return str(path)

    
    def get_model_performance(self):

        models = [

            ("ASL CNN", "ASL", "CNN",
             "asl_cnn_evaluation.json"),

            ("ISL CNN", "ISL", "CNN",
             "isl_cnn_evaluation.json"),

            ("ASL Random Forest", "ASL", "RF",
             "asl_landmark_evaluation.json"),

            ("ISL Random Forest", "ISL", "RF",
             "isl_landmark_evaluation.json"),

            ("ASL Improved RF", "ASL", "RF",
             "asl_landmark_improvement.json"),

            ("ASL LSTM", "ASL", "LSTM",
             "asl_lstm_evaluation.json"),

            ("ISL LSTM", "ISL", "LSTM",
             "isl_lstm_evaluation.json")

        ]

        results = []

        for name, language, algorithm, filename in models:

            path = BASE_DIR / "reports" / filename

            accuracy = None
            status = "Report unavailable"

            if path.is_file():

                try:

                    with open(
                        path,
                        encoding="utf-8"
                    ) as file:

                        report = json.load(file)

                    keys = [

                        "improved_dataset_accuracy",

                        "improved_original_accuracy",

                        "test_accuracy_percent",

                        "test_accuracy",

                        "accuracy_percent",

                        "accuracy"

                    ]

                    for key in keys:

                        value = report.get(key)

                        if (
                            isinstance(value, (int, float))
                            and not isinstance(value, bool)
                            and math.isfinite(value)
                            and 0 <= value <= 100
                        ):

                            accuracy = float(value)

                            if (
                                "percent" not in key
                                and accuracy <= 1
                            ):

                                accuracy *= 100

                            break

                    status = (
                        "Evaluated"
                        if accuracy is not None
                        else "Accuracy field unavailable"
                    )

                except (
                    OSError,
                    ValueError,
                    TypeError,
                    AttributeError
                ):

                    status = "Unable to read report"

            results.append({

                "name": name,

                "language": language,

                "algorithm": algorithm,

                "accuracy": (
                    round(accuracy, 2)
                    if accuracy is not None
                    else None
                ),

                "status": status,

                "report": filename

            })

        return results


    def get_dataset_analytics(self):

        results = []

        for language in ["ASL", "ISL"]:

            folder = (
                BASE_DIR / "dataset"
                / "processed" / language
            )

            distribution = {}

            if folder.is_dir():

                for label in sorted(folder.iterdir()):

                    if not label.is_dir():

                        continue

                    if (
                        len(label.name) != 1
                        or label.name not in
                        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    ):

                        continue

                    count = sum(

                        1 for path in label.iterdir()

                        if path.is_file()
                        and path.suffix.lower() in [
                            ".jpg", ".jpeg",
                            ".png", ".bmp"
                        ]

                    )

                    distribution[label.name] = count

            results.append({

                "language": language,

                "total_images": sum(
                    distribution.values()
                ),

                "classes": len(distribution),

                "distribution": distribution,

                "available": folder.is_dir()

            })

        return results


    def get_dashboard_data(self):

        return {

            "overview": self.get_overview(),

            "models": self.get_model_performance(),

            "datasets": self.get_dataset_analytics(),

            "ASL": self.get_language_analytics("ASL"),

            "ISL": self.get_language_analytics("ISL"),

            "ASL_mastery":
                self.get_alphabet_mastery("ASL"),

            "ISL_mastery":
                self.get_alphabet_mastery("ISL"),

            "generated_at":
                datetime.now().isoformat()

        }


    def export_dashboard_json(self):

        path = (
            REPORT_DIR / "dashboard_analytics.json"
        )

        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.get_dashboard_data(),
                file,
                indent=4
            )

        return str(path)



    def generate_all_reports(self):

        files = []

        files.append(
            self.export_json()
        )

        files.append(
            self.generate_language_chart()
        )

        for language in ["ASL", "ISL"]:

            files.append(
                self.export_csv(language)
            )

            chart = self.generate_mastery_chart(
                language
            )

            if chart:

                files.append(chart)

        return files


if __name__ == "__main__":

    print("=" * 55)

    print("SIGNBRIDGE AI PRO")

    print("ADVANCED ANALYTICS ENGINE")

    print("=" * 55)

    engine = AnalyticsEngine()

    print("\nOVERALL STATISTICS:")

    print(engine.get_overview())

    print("\nASL ANALYTICS:")

    print(engine.get_language_analytics("ASL"))

    print("\nISL ANALYTICS:")

    print(engine.get_language_analytics("ISL"))

    print("\nGENERATING REPORTS...")

    files = engine.generate_all_reports()

    for path in files:

        print("Saved:", path)

    print("\nAnalytics engine initialized successfully!")
