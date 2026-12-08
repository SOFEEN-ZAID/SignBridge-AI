
import cv2
import time
import numpy as np

from config import CAMERA_INDEX

from core.hand_tracker import HandTracker
from core.landmark_predictor import LandmarkPredictor
from core.learning_engine import LearningEngine


BLUE = (255, 190, 50)
GREEN = (80, 230, 100)
WHITE = (255, 255, 255)
YELLOW = (0, 220, 255)
RED = (70, 70, 255)
DARK = (22, 17, 12)
PANEL = (42, 32, 24)
GRAY = (160, 160, 160)


def put_text(
    frame, text, x, y,
    scale=0.6,
    color=WHITE,
    thickness=1
):

    cv2.putText(
        frame,
        str(text),
        (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA
    )


def draw_bar(frame, x, y, width, value):

    value = max(0, min(100, value))

    cv2.rectangle(
        frame,
        (x, y),
        (x + width, y + 15),
        (75, 75, 75),
        -1
    )

    filled = int(width * value / 100)

    if filled > 0:

        cv2.rectangle(
            frame,
            (x, y),
            (x + filled, y + 15),
            GREEN if value >= 80 else YELLOW,
            -1
        )


def draw_dashboard(
    camera,
    engine,
    predictor,
    prediction,
    fps,
    weak_signs,
    auto_next,
    mirror,
    flip
):

    width = 1200
    height = 720

    frame = np.full(
        (height, width, 3),
        DARK,
        dtype=np.uint8
    )

    stats = engine.get_statistics()

    # Header

    put_text(
        frame,
        "SIGNBRIDGE AI PRO",
        20, 35, 0.95, BLUE, 2
    )

    put_text(
        frame,
        "INTELLIGENT LEARNING LAB V2",
        20, 65, 0.65
    )

    put_text(
        frame,
        f"Language: {engine.language}",
        850, 30, 0.6, GREEN
    )

    put_text(
        frame,
        f"FPS: {fps:.1f}",
        850, 60, 0.55
    )

    # Camera preview

    camera_height, camera_width = camera.shape[:2]

    scale = min(
        720 / camera_width,
        540 / camera_height
    )

    resized_width = int(camera_width * scale)
    resized_height = int(camera_height * scale)

    preview = cv2.resize(
        camera,
        (resized_width, resized_height)
    )

    x = 20 + (720 - resized_width) // 2
    y = 85 + (540 - resized_height) // 2

    frame[
        y:y + resized_height,
        x:x + resized_width
    ] = preview

    # Challenge panel

    cv2.rectangle(
        frame,
        (760, 85),
        (1180, 260),
        PANEL,
        -1
    )

    put_text(
        frame,
        "CURRENT CHALLENGE",
        780, 115, 0.65, BLUE, 2
    )

    put_text(
        frame,
        stats["target_sign"],
        925, 205, 2.8, GREEN, 4
    )

    put_text(
        frame,
        "Show this sign and hold steadily",
        780, 242, 0.55
    )

    # Prediction panel

    cv2.rectangle(
        frame,
        (760, 275),
        (1180, 405),
        PANEL,
        -1
    )

    sign = prediction.get("sign", "Unknown")

    confidence = float(
        prediction.get("confidence", 0)
    )

    put_text(
        frame,
        f"Prediction: {sign}",
        780, 310, 0.8, GREEN, 2
    )

    put_text(
        frame,
        f"Confidence: {confidence:.1f}%",
        780, 345, 0.6
    )

    draw_bar(
        frame,
        780, 360, 375,
        confidence
    )

    put_text(
        frame,
        f"{stats['difficulty']} | XP: {stats['session_xp']} | LVL: {stats['level']}",
        780, 395, 0.5, BLUE
    )

    # Practice statistics

    cv2.rectangle(
        frame,
        (760, 420),
        (1180, 625),
        PANEL,
        -1
    )

    put_text(
        frame,
        "PRACTICE PERFORMANCE",
        780, 450, 0.6, BLUE, 2
    )

    put_text(
        frame,
        f"Attempts: {stats['total_attempts']}",
        780, 480
    )

    put_text(
        frame,
        f"Correct: {stats['correct_attempts']}",
        780, 510, 0.6, GREEN
    )

    put_text(
        frame,
        f"Incorrect: {stats['incorrect_attempts']}",
        980, 510, 0.55, RED
    )

    put_text(
        frame,
        f"Accuracy: {stats['accuracy']:.1f}%",
        780, 540, 0.65, BLUE
    )

    put_text(
        frame,
        f"Streak: {stats['streak']}",
        780, 570
    )

    put_text(
        frame,
        f"Best: {stats['best_streak']}",
        980, 570
    )

    weak_text = ", ".join(
        item["sign"]
        for item in weak_signs[:5]
    )

    put_text(
        frame,
        "Practice more: " + (
            weak_text or "None yet"
        ),
        780, 605, 0.55, YELLOW
    )

    # Feedback

    feedback = stats["feedback"]

    feedback_color = WHITE

    if feedback.startswith("Correct!"):

        feedback_color = GREEN

    elif feedback.startswith("Try again!"):

        feedback_color = YELLOW

    put_text(
        frame,
        feedback[:95],
        20, 650, 0.6,
        feedback_color, 2
    )

    put_text(
        frame,
        f"Auto Next: {'ON' if auto_next else 'OFF'}"
        f" | Mirror: {mirror} | Flip: {flip}"
        f" | Smart Practice: {'ON' if stats['personalized'] else 'OFF'}",
        20, 675, 0.5, BLUE
    )

    put_text(
        frame,
        "1: ASL | 2: ISL | N: Next | L: Select | A: Auto Next | W: Weak Sign",
        20, 695, 0.48
    )

    put_text(
        frame,
        "D: Difficulty | T: Smart Mode | E: Achievements | M/F: Orientation | R: Reset | P: Progress | Q: Quit",
        20, 714, 0.48
    )

    return frame


def main():

    print("=" * 60)
    print("SIGNBRIDGE AI PRO")
    print("INTELLIGENT LEARNING LAB V2")
    print("=" * 60)

    tracker = HandTracker()

    predictor = LandmarkPredictor(
        confidence_threshold=0.65
    )

    engine = LearningEngine()

    engine.set_difficulty("BEGINNER")

    predictor.set_threshold(
    engine.confidence_threshold / 100
)

    mirror = False
    flip = False

    auto_next = True

    next_challenge_time = None

    cap = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_MSMF
    )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():

        print("ERROR: Camera not available.")

        cap.release()
        tracker.close()

        return

    fps = 0.0

    previous_time = time.perf_counter()

    weak_signs = engine.get_weak_signs()

    window_name = "SignBridge AI - Learning Lab V2"

    cv2.namedWindow(
        window_name,
        cv2.WINDOW_NORMAL
    )

    cv2.resizeWindow(
        window_name,
        1200, 720
    )

    def reset_tracking():

        nonlocal next_challenge_time

        predictor.reset()

        engine.reset_tracking()

        engine.awaiting_release = True

        engine.release_started = None

        next_challenge_time = None

    print("\nKeyboard controls:")
    print("1 - ASL")
    print("2 - ISL")
    print("N - Next challenge")
    print("L - Select alphabet")
    print("A - Toggle automatic next challenge")
    print("W - Practice weak alphabet")
    print("M - Mirror camera")
    print("F - Flip landmark orientation")
    print("R - Reset session")
    print("P - Learning progress")
    print("Q - Quit")

    try:

        while True:

            success, frame = cap.read()

            if not success:

                print("Camera frame unavailable.")

                break

            if mirror:

                frame = cv2.flip(frame, 1)

            clean_frame = frame.copy()

            frame, hands = tracker.detect(frame)

            now = time.perf_counter()

            current_fps = 1 / max(
                now - previous_time,
                0.000001
            )

            fps = (
                fps * 0.9
                + current_fps * 0.1
            )

            previous_time = now

            # Prevent invalid ASL hand input.

            if engine.language == "ASL" and len(hands) > 1:

                predictor.reset()

                prediction = {
                    "sign": "Unknown",
                    "confidence": 0.0,
                    "accepted": False,
                    "status": "Show one hand for ASL"
                }

            else:

                prediction = predictor.predict(
                    clean_frame,
                    hands
                )

            # Automatic practice evaluation

            if next_challenge_time is None:

                attempt = engine.update(
                    prediction
                )

                if attempt is not None:

                    print("\nPractice result:")
                    print(attempt)

                    weak_signs = (
                        engine.get_weak_signs()
                    )

                    if (
                        auto_next
                        and attempt.get("correct")
                    ):

                        next_challenge_time = (
                            time.monotonic() + 1.5
                        )

            # Automatic next challenge

            if (
                next_challenge_time is not None
                and time.monotonic()
                >= next_challenge_time
            ):

                engine.next_challenge()

                reset_tracking()

            dashboard = draw_dashboard(
                frame,
                engine,
                predictor,
                prediction,
                fps,
                weak_signs,
                auto_next,
                mirror,
                flip
            )

            cv2.imshow(
                window_name,
                dashboard
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

            elif key in [ord("1"), ord("2")]:

                language = (
                    "ASL"
                    if key == ord("1")
                    else "ISL"
                )

                predictor.set_language(language)
                engine.set_language(language)

                mirror = False
                flip = False

                predictor.set_orientation(False)

                weak_signs = engine.get_weak_signs()

                reset_tracking()

            elif key == ord("n"):

                engine.next_challenge()

                reset_tracking()

            elif key == ord("a"):

                auto_next = not auto_next

                next_challenge_time = None

                print("Automatic next:", auto_next)

            elif key == ord("w"):

                if weak_signs:

                    weakest = min(
                        weak_signs,
                        key=lambda item: item["accuracy"]
                    )

                    engine.set_target(
                        weakest["sign"]
                    )

                    reset_tracking()

                    print(
                        "Practicing weak sign:",
                        weakest["sign"]
                    )

                else:

                    print(
                        "No weak signs identified yet."
                    )

            elif key == ord("l"):

                print(
                    "\nAvailable alphabets:",
                    engine.get_alphabet()
                )

                sign = input(
                    "Enter alphabet: "
                ).strip().upper()

                try:

                    engine.set_target(sign)

                    reset_tracking()

                except ValueError as error:

                    print(error)

                previous_time = time.perf_counter()

            
            elif key == ord("d"):

                difficulty = engine.cycle_difficulty()

                predictor.set_threshold(
                    engine.confidence_threshold / 100
                )

                reset_tracking()

                print("Difficulty:", difficulty)

            elif key == ord("t"):

                personalized = engine.toggle_personalized()

                reset_tracking()

                print("Personalized mode:", personalized)

            elif key == ord("e"):

                print("\nPERSONALIZED RECOMMENDATIONS")

                for item in engine.get_recommendations():

                    print(
                        item["sign"],
                        "-",
                        item["reason"]
                    )

                print("\nACHIEVEMENTS")

                achievements = engine.get_achievements()

                for achievement in achievements:

                    print(achievement)

                if not achievements:

                    print("No achievements yet.")

                print("\nSession XP:", engine.session_xp)

                print("Level:", engine.get_level())


            
            elif key == ord("m"):

                mirror = not mirror

                reset_tracking()

            elif key == ord("f"):

                flip = not flip

                predictor.set_orientation(flip)

                reset_tracking()

            elif key == ord("r"):

                engine.reset_session()

                reset_tracking()

                weak_signs = engine.get_weak_signs()

                print("Practice session reset.")

            elif key == ord("p"):

                print("\n" + "=" * 50)
                print("LEARNING PROGRESS")

                for item in engine.get_progress():

                    print(item)

                print("\nSESSION STATISTICS")
                print(engine.get_statistics())
                print("=" * 50)

    finally:

        cap.release()
        tracker.close()

        cv2.destroyAllWindows()

        print("\nFINAL SESSION STATISTICS")
        print(engine.get_statistics())
        print("\nLearning Lab closed.")


if __name__ == "__main__":

    main()
