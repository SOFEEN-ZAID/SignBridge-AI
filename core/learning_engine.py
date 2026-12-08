
import random
import string
import time
import math

from core.database import Database


class LearningEngine:

    DIFFICULTIES = {

        "BEGINNER": {
            "confidence": 65.0,
            "hold_time": 0.8,
            "xp": 10
        },

        "INTERMEDIATE": {
            "confidence": 75.0,
            "hold_time": 1.0,
            "xp": 20
        },

        "ADVANCED": {
            "confidence": 85.0,
            "hold_time": 1.5,
            "xp": 30
        }

    }

    def __init__(self):

        self.database = Database()

        self.language = "ASL"
        self.target_sign = None

        self.total_attempts = 0
        self.correct_attempts = 0
        self.incorrect_attempts = 0

        self.streak = 0
        self.best_streak = 0

        self.session_xp = 0

        self.difficulty = "BEGINNER"

        self.confidence_threshold = 65.0
        self.hold_time = 0.8

        self.personalized = True

        self.current_prediction = None
        self.prediction_started = None

        self.awaiting_release = False
        self.release_started = None

        self.started_at = time.monotonic()

        self.feedback = "Ready to practice"

        self.recommendation_reason = ""

        self.next_challenge()

    # Supported static alphabet

    def get_alphabet(self):

        alphabet = list(string.ascii_uppercase)

        if self.language == "ASL":

            alphabet.remove("J")
            alphabet.remove("Z")

        return alphabet

    # Language selection

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Language must be ASL or ISL."
            )

        self.language = language

        self.reset_session()

    # Difficulty selection

    def set_difficulty(self, difficulty):

        difficulty = difficulty.upper()

        if difficulty not in self.DIFFICULTIES:

            raise ValueError(
                "Invalid difficulty level."
            )

        self.difficulty = difficulty

        settings = self.DIFFICULTIES[difficulty]

        self.confidence_threshold = (
            settings["confidence"]
        )

        self.hold_time = settings["hold_time"]

        self.reset_tracking()

        self.feedback = (
            f"Difficulty: {difficulty}"
        )

        return settings.copy()

    def cycle_difficulty(self):

        levels = list(self.DIFFICULTIES.keys())

        index = levels.index(self.difficulty)

        next_level = levels[
            (index + 1) % len(levels)
        ]

        self.set_difficulty(next_level)

        return next_level

    # Reset prediction tracking

    def reset_tracking(self):

        self.current_prediction = None
        self.prediction_started = None

        self.awaiting_release = True
        self.release_started = None

    # Learning progress

    def get_progress(self):

        return self.database.get_learning_progress(
            self.language
        )

    # Complete alphabet progress

    def get_alphabet_progress(self):

        records = {

            item["sign"]: item

            for item in self.get_progress()

        }

        results = []

        for sign in self.get_alphabet():

            record = records.get(sign, {})

            attempts = int(
                record.get("attempts", 0)
            )

            correct = int(
                record.get("correct", 0)
            )

            accuracy = (
                correct / attempts * 100
                if attempts else 0.0
            )

            if attempts == 0:

                status = "UNPRACTICED"

            elif attempts < 3:

                status = "LEARNING"

            elif accuracy >= 90:

                status = "STRONG"

            elif accuracy >= 70:

                status = "IMPROVING"

            else:

                status = "NEEDS PRACTICE"

            results.append({

                "sign": sign,

                "attempts": attempts,

                "correct": correct,

                "accuracy": round(accuracy, 2),

                "status": status

            })

        return results

    # Identify weak letters

    def get_weak_signs(self):

        return sorted(

            [

                item

                for item in self.get_alphabet_progress()

                if item["status"] == "NEEDS PRACTICE"

            ],

            key=lambda item: item["accuracy"]

        )

    # Personalized recommendations

    def get_recommendations(self, limit=5):

        progress = self.get_alphabet_progress()

        recommendations = []

        for item in progress:

            sign = item["sign"]
            attempts = item["attempts"]
            accuracy = item["accuracy"]

            if attempts == 0:

                priority = 85

                reason = "Not practiced yet"

            elif attempts < 3:

                priority = 70

                reason = "More practice needed"

            elif accuracy < 70:

                priority = 100 + (70 - accuracy)

                reason = "Low practice accuracy"

            elif accuracy < 90:

                priority = 50

                reason = "Improve consistency"

            else:

                priority = 10

                reason = "Revision practice"

            recommendations.append({

                "sign": sign,

                "priority": priority,

                "accuracy": accuracy,

                "attempts": attempts,

                "reason": reason

            })

        recommendations.sort(

            key=lambda item: (
                -item["priority"],
                item["attempts"]
            )

        )

        return recommendations[:max(0, int(limit))]

    # Select next challenge

    def next_challenge(self):

        alphabet = self.get_alphabet()

        choices = [

            sign for sign in alphabet

            if sign != self.target_sign

        ]

        if self.personalized:

            recommendations = [

                item

                for item in self.get_recommendations(
                    limit=len(alphabet)
                )

                if item["sign"] in choices

            ]

            if recommendations:

                selected = random.choice(
                    recommendations[:5]
                )

                self.target_sign = selected["sign"]

                self.recommendation_reason = (
                    selected["reason"]
                )

            else:

                self.target_sign = random.choice(
                    choices
                )

                self.recommendation_reason = (
                    "General practice"
                )

        else:

            self.target_sign = random.choice(
                choices
            )

            self.recommendation_reason = (
                "Random challenge"
            )

        self.reset_tracking()

        self.feedback = (
            f"Show the sign for {self.target_sign}"
        )

        return self.target_sign

    # Manual challenge

    def set_target(self, sign):

        sign = sign.strip().upper()

        if sign not in self.get_alphabet():

            raise ValueError(
                "Unsupported static alphabet."
            )

        self.target_sign = sign

        self.recommendation_reason = (
            "Manually selected"
        )

        self.reset_tracking()

        self.feedback = (
            f"Practice sign: {sign}"
        )

    # Personalized mode

    def toggle_personalized(self):

        self.personalized = not self.personalized

        self.next_challenge()

        return self.personalized

    # XP system

    def get_level(self):

        return 1 + self.session_xp // 100

    # Session achievements

    def get_achievements(self):

        achievements = []

        if self.correct_attempts >= 1:

            achievements.append("First Success")

        if self.best_streak >= 5:

            achievements.append("Five Sign Streak")

        if self.best_streak >= 10:

            achievements.append("Ten Sign Streak")

        if self.correct_attempts >= 25:

            achievements.append("Dedicated Learner")

        if (
            self.total_attempts >= 10
            and self.get_accuracy() >= 90
        ):

            achievements.append("High Accuracy")

        if self.session_xp >= 500:

            achievements.append("500 XP Club")

        return achievements

    # Evaluate practice attempt

    def submit_attempt(self, sign, confidence):

        sign = str(sign).upper()

        confidence = float(confidence)

        if self.awaiting_release:

            return None

        if sign not in self.get_alphabet():

            return None

        if not math.isfinite(confidence):

            return None

        if not (
            self.confidence_threshold
            <= confidence <= 100
        ):

            return None

        target = self.target_sign

        correct = sign == target

        self.database.update_learning(
            self.language,
            target,
            correct
        )

        self.total_attempts += 1

        xp_earned = 0

        if correct:

            self.correct_attempts += 1
            self.streak += 1

            self.best_streak = max(
                self.best_streak,
                self.streak
            )

            xp_earned = self.DIFFICULTIES[
                self.difficulty
            ]["xp"]

            self.session_xp += xp_earned

            self.feedback = (
                f"Correct! {target} | +{xp_earned} XP"
            )

        else:

            self.incorrect_attempts += 1
            self.streak = 0

            self.feedback = (
                f"Try again! Expected {target}, "
                f"detected {sign}"
            )

        self.reset_tracking()

        return {

            "target": target,

            "prediction": sign,

            "confidence": confidence,

            "correct": correct,

            "feedback": self.feedback,

            "streak": self.streak,

            "difficulty": self.difficulty,

            "xp_earned": xp_earned,

            "session_xp": self.session_xp,

            "level": self.get_level(),

            "achievements": self.get_achievements()

        }

    # Live prediction evaluation

    def update(self, prediction):

        now = time.monotonic()

        status = prediction.get("status", "")

        if status == "No hands detected":

            self.current_prediction = None
            self.prediction_started = None

            if self.release_started is None:

                self.release_started = now

            elif now - self.release_started >= 0.4:

                self.awaiting_release = False

            return None

        self.release_started = None

        if self.awaiting_release:

            return None

        if (
            not prediction.get("accepted", False)
            or prediction.get("language", self.language)
            != self.language
            or not prediction.get("model_ready", True)
        ):

            self.current_prediction = None
            self.prediction_started = None

            return None

        sign = str(
            prediction.get("sign", "Unknown")
        ).upper()

        confidence = float(
            prediction.get("confidence", 0)
        )

        if (
            sign not in self.get_alphabet()
            or not math.isfinite(confidence)
            or not (
                self.confidence_threshold
                <= confidence <= 100
            )
        ):

            self.current_prediction = None
            self.prediction_started = None

            return None

        if (
            sign != self.current_prediction
            or self.prediction_started is None
        ):

            self.current_prediction = sign

            self.prediction_started = now

            return None

        elapsed = now - self.prediction_started

        if elapsed >= self.hold_time:

            return self.submit_attempt(
                sign,
                confidence
            )

        return None

    # Practice accuracy

    def get_accuracy(self):

        if self.total_attempts == 0:

            return 0.0

        return round(

            self.correct_attempts
            / self.total_attempts
            * 100,

            2

        )

    # Session statistics

    def get_statistics(self):

        return {

            "language": self.language,

            "target_sign": self.target_sign,

            "total_attempts": self.total_attempts,

            "correct_attempts": self.correct_attempts,

            "incorrect_attempts": self.incorrect_attempts,

            "accuracy": self.get_accuracy(),

            "streak": self.streak,

            "best_streak": self.best_streak,

            "difficulty": self.difficulty,

            "confidence_threshold":
                self.confidence_threshold,

            "hold_time": self.hold_time,

            "session_xp": self.session_xp,

            "level": self.get_level(),

            "xp_to_next_level":
                100 - self.session_xp % 100,

            "personalized": self.personalized,

            "recommendation_reason":
                self.recommendation_reason,

            "achievements":
                self.get_achievements(),

            "duration": round(
                time.monotonic() - self.started_at,
                2
            ),

            "feedback": self.feedback

        }

    # Reset practice session

    def reset_session(self):

        self.total_attempts = 0
        self.correct_attempts = 0
        self.incorrect_attempts = 0

        self.streak = 0
        self.best_streak = 0

        self.session_xp = 0

        self.started_at = time.monotonic()

        self.target_sign = None

        self.reset_tracking()

        self.next_challenge()


# Engine testing

if __name__ == "__main__":

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("SMART LEARNING ENGINE V3")
    print("=" * 60)

    engine = LearningEngine()

    for language in ["ASL", "ISL"]:

        engine.set_language(language)

        print("\nLANGUAGE:", language)

        expected = 24 if language == "ASL" else 26

        assert len(engine.get_alphabet()) == expected

        print("Alphabet classes:", expected)

        for difficulty in engine.DIFFICULTIES:

            settings = engine.set_difficulty(
                difficulty
            )

            assert (
                engine.confidence_threshold
                == settings["confidence"]
            )

            print(
                difficulty,
                "| Confidence:",
                engine.confidence_threshold,
                "| Hold:",
                engine.hold_time,
                "| XP:",
                settings["xp"]
            )

        print("\nRecommended signs:")

        for item in engine.get_recommendations():

            print(
                item["sign"],
                "-",
                item["reason"]
            )

        assert len(
            engine.get_alphabet_progress()
        ) == expected

        engine.reset_tracking()

        assert engine.awaiting_release

        assert engine.update({
            "accepted": True,
            "sign": engine.target_sign,
            "confidence": 100.0
        }) is None

    engine.set_language("ASL")
    engine.set_difficulty("BEGINNER")

    print("\nFINAL STATISTICS")

    for key, value in engine.get_statistics().items():

        print(f"{key}: {value}")

    print("\n" + "=" * 60)
    print("SMART LEARNING ENGINE TESTS PASSED")
    print("=" * 60)
