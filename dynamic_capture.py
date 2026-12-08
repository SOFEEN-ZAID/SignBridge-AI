
import cv2
import time

from config import (
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT
)

from core.hand_tracker import HandTracker
from core.dynamic_collector import DynamicCollector


WINDOW_NAME = "SignBridge AI Pro - Dynamic Capture"


def draw_interface(frame, collector, hands, fps):

    height, width = frame.shape[:2]

    status = collector.get_status()

    # Header

    cv2.rectangle(
        frame,
        (0, 0),
        (width, 80),
        (25, 25, 35),
        -1
    )

    cv2.putText(
        frame,
        "SIGNBRIDGE AI PRO",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (255, 200, 50),
        2
    )

    cv2.putText(
        frame,
        "DYNAMIC SIGN DATA COLLECTION",
        (20, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (220, 220, 220),
        1
    )

    # Information panel

    cv2.rectangle(
        frame,
        (10, 95),
        (min(350, width - 10), 340),
        (30, 30, 40),
        -1
    )

    information = [

        f"Language: {status['language']}",

        f"Sign: {status['label'] or 'Not selected'}",

        f"Hands: {len(hands)}",

        f"FPS: {fps:.1f}",

        f"Samples: {status['samples']}",

        f"Frames: {status['frames']}/30"

    ]

    for index, line in enumerate(information):

        cv2.putText(
            frame,
            line,
            (25, 125 + index * 32),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            1
        )

    # Recording progress

    progress = status["progress"]

    if status["status"] == "Sequence saved successfully":
        progress = 100

    bar_width = min(300, width - 50)

    cv2.rectangle(
        frame,
        (25, 300),
        (25 + bar_width, 320),
        (80, 80, 80),
        -1
    )

    filled = int(
        bar_width * progress / 100
    )

    cv2.rectangle(
        frame,
        (25, 300),
        (25 + filled, 320),
        (50, 220, 100),
        -1
    )

    # Recording indicator

    if collector.recording:

        cv2.circle(
            frame,
            (width - 150, 110),
            10,
            (0, 0, 255),
            -1
        )

        cv2.putText(
            frame,
            "REC",
            (width - 125, 118),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    # Footer

    cv2.rectangle(
        frame,
        (0, height - 95),
        (width, height),
        (25, 25, 35),
        -1
    )

    cv2.putText(
        frame,
        status["status"],
        (20, height - 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (80, 230, 120),
        2
    )

    cv2.putText(
        frame,
        "1: ASL | 2: ISL | L: Label | R: Record",
        (20, height - 32),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (230, 230, 230),
        1
    )

    cv2.putText(
        frame,
        "C: Cancel | Q: Quit",
        (20, height - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (230, 230, 230),
        1
    )

    return frame


def main():

    print("=" * 55)
    print("SIGNBRIDGE AI PRO")
    print("LIVE DYNAMIC DATA COLLECTION")
    print("=" * 55)

    print("\nKeyboard controls:")
    print("1 - ASL mode")
    print("2 - ISL mode")
    print("L - Set sign label")
    print("R - Record movement")
    print("C - Cancel recording")
    print("Q - Quit")

    tracker = HandTracker()

    collector = DynamicCollector()

    cap = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_MSMF
    )

    cap.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        FRAME_WIDTH
    )

    cap.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        FRAME_HEIGHT
    )

    if not cap.isOpened():

        print("ERROR: Camera could not open.")

        cap.release()
        tracker.close()

        return

    previous_time = time.perf_counter()

    fps = 0.0

    try:

        while True:

            success, frame = cap.read()

            if not success:

                print("Unable to read camera frame.")

                break

            frame = cv2.flip(frame, 1)

            frame, hands = tracker.detect(frame)

            now = time.perf_counter()

            current_fps = 1 / max(
                now - previous_time,
                0.000001
            )

            fps = (
                0.9 * fps
                + 0.1 * current_fps
            )

            previous_time = now

            saved_path = collector.update(hands)

            if saved_path:

                print("\nSequence saved!")

                print("Language:", collector.language)

                print("Sign:", collector.label)

                print(
                    "Total samples:",
                    collector.count_samples()
                )

                print("File:", saved_path)

            frame = draw_interface(
                frame,
                collector,
                hands,
                fps
            )

            cv2.imshow(
                WINDOW_NAME,
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("1"):

                collector.set_language("ASL")

                print("ASL mode selected")

            elif key == ord("2"):

                collector.set_language("ISL")

                print("ISL mode selected")

            elif key in [ord("l"), ord("L")]:

                collector.cancel()

                print("\nClick the terminal.")

                label = input(
                    "Enter sign label: "
                )

                try:

                    collector.set_label(label)

                    print(
                        "Selected sign:",
                        collector.label
                    )

                    print(
                        "Existing samples:",
                        collector.count_samples()
                    )

                except ValueError as error:

                    print(error)

                previous_time = time.perf_counter()

            elif key in [ord("r"), ord("R")]:

                if collector.recording:

                    continue

                if not hands:

                    collector.status = (
                        "Show your hand first"
                    )

                    continue

                if collector.start():

                    print(
                        "Recording started:",
                        collector.label
                    )

            elif key in [ord("c"), ord("C")]:

                collector.cancel()

                print("Recording cancelled")

            elif key in [ord("q"), ord("Q")]:

                break

    finally:

        collector.cancel()

        cap.release()

        tracker.close()

        cv2.destroyAllWindows()

        print("\nDynamic capture closed safely.")


if __name__ == "__main__":

    main()
