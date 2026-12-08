
from core.learning_engine import LearningEngine


class LearningAssistant:

    def __init__(self, engine=None):

        self.engine = (
            engine if engine is not None
            else LearningEngine()
        )

    def get_summary(self):

        progress = self.engine.get_alphabet_progress()

        attempts = sum(
            item["attempts"] for item in progress
        )

        correct = sum(
            item["correct"] for item in progress
        )

        practiced = [
            item for item in progress
            if item["attempts"] > 0
        ]

        strong = [
            item["sign"] for item in progress
            if item["status"] == "STRONG"
        ]

        weak = [
            item["sign"] for item in progress
            if item["status"] == "NEEDS PRACTICE"
        ]

        unpracticed = [
            item["sign"] for item in progress
            if item["attempts"] == 0
        ]

        accuracy = (
            correct / attempts * 100
            if attempts else 0.0
        )

        return {
            "language": self.engine.language,
            "attempts": attempts,
            "correct": correct,
            "accuracy": round(accuracy, 2),
            "practiced": len(practiced),
            "total_signs": len(progress),
            "strong": strong,
            "weak": weak,
            "unpracticed": unpracticed
        }

    def recommend_difficulty(self):

        summary = self.get_summary()

        attempts = summary["attempts"]
        accuracy = summary["accuracy"]

        if attempts < 20 or accuracy < 75:

            return "BEGINNER"

        if attempts < 50 or accuracy < 90:

            return "INTERMEDIATE"

        return "ADVANCED"

    def get_practice_plan(self):

        recommendations = (
            self.engine.get_recommendations(limit=5)
        )

        return [
            {
                "sign": item["sign"],
                "suggested_attempts": 5,
                "reason": item["reason"]
            }
            for item in recommendations
        ]

    def get_feedback(self):

        summary = self.get_summary()

        if summary["attempts"] == 0:

            return (
                "Welcome to SignBridge! "
                "Start with beginner practice. "
                "Your recommendations will improve "
                "as you complete more challenges."
            )

        if summary["weak"]:

            letters = ", ".join(
                summary["weak"][:5]
            )

            return (
                f"Focus on {letters}. "
                "Practice each sign slowly and "
                "check your hand position."
            )

        if summary["unpracticed"]:

            letters = ", ".join(
                summary["unpracticed"][:5]
            )

            return (
                f"Try these unpracticed signs: {letters}. "
                "Keep exploring the alphabet."
            )

        return (
            "Continue reviewing your alphabet "
            "and improving consistency."
        )

    def ask(self, question):

        question = str(question).strip().lower()

        summary = self.get_summary()

        if not question:

            return "Please enter a question."

        if any(word in question for word in [
            "weak", "difficult letters",
            "mistake", "struggle"
        ]):

            if not summary["weak"]:

                return (
                    "No weak signs identified yet. "
                    "At least three attempts per sign "
                    "are needed for assessment."
                )

            return (
                "Signs needing practice: "
                + ", ".join(summary["weak"])
            )

        elif any(word in question for word in [
            "accuracy", "score", "performance"
        ]):

            return (
                f"Your saved {summary['language']} "
                f"practice accuracy is "
                f"{summary['accuracy']}%, "
                f"based on {summary['attempts']} attempts. "
                "This measures agreement with the model."
            )

        elif any(word in question for word in [
            "difficulty", "beginner",
            "intermediate", "advanced"
        ]):

            return (
                "Recommended difficulty: "
                + self.recommend_difficulty()
            )

        elif any(word in question for word in [
            "strong", "mastered", "best letters"
        ]):

            if not summary["strong"]:

                return (
                    "No strong signs identified yet. "
                    "Keep practicing."
                )

            return (
                "Signs with strong practice results: "
                + ", ".join(summary["strong"])
            )

        elif any(word in question for word in [
            "practice", "plan", "recommend",
            "next", "improve"
        ]):

            plan = self.get_practice_plan()

            lines = ["Your recommended practice plan:"]

            for item in plan:

                lines.append(
                    f"{item['sign']}: "
                    f"{item['suggested_attempts']} attempts "
                    f"({item['reason']})"
                )

            return "\n".join(lines)

        elif any(word in question for word in [
            "progress", "summary", "report"
        ]):

            return (
                f"Language: {summary['language']}\n"
                f"Attempts: {summary['attempts']}\n"
                f"Correct: {summary['correct']}\n"
                f"Accuracy: {summary['accuracy']}%\n"
                f"Practiced signs: "
                f"{summary['practiced']}/"
                f"{summary['total_signs']}"
            )

        elif any(word in question for word in [
            "xp", "level", "achievement"
        ]):

            return (
                "XP and achievements are tracked "
                "during each Learning Lab session. "
                "Correct signs earn 10, 20 or 30 XP "
                "depending on difficulty. "
                "Every 100 XP increases your level."
            )

        elif any(word in question for word in [
            "camera", "confidence", "recognition"
        ]):

            return (
                "Keep your hands visible, use good "
                "lighting and hold static signs steadily. "
                "A low confidence score can indicate "
                "model uncertainty, not necessarily "
                "an incorrect sign."
            )

        elif question in [
            "hello", "hi", "hey"
        ]:

            return (
                "Hello! I am the SignBridge Learning "
                "Assistant. Ask me about your progress, "
                "weak signs or recommended practice."
            )

        return (
            "I can help with practice plans, accuracy, "
            "progress, difficulty, weak signs, "
            "strong signs and recognition tips."
        )


if __name__ == "__main__":

    assistant = LearningAssistant()

    print("=" * 55)
    print("SIGNBRIDGE LEARNING ASSISTANT")
    print("=" * 55)

    for language in ["ASL", "ISL"]:

        assistant.engine.set_language(language)

        print("\nLANGUAGE:", language)

        print(assistant.ask("Show my progress"))

        print(assistant.ask("Recommend difficulty"))

        print(assistant.ask("What should I practice?"))

        print(assistant.get_feedback())

    print("\nASSISTANT SMOKE TEST COMPLETED")
