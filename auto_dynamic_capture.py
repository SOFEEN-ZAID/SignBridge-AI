
import cv2
import time

from pathlib import Path

from config import CAMERA_INDEX
from core.hand_tracker import HandTracker
from core.dynamic_collector import DynamicCollector


BASE_DIR = Path(__file__).resolve().parent

TARGET = 50
BREAK_TIME = 2.0


def main():

    tracker = HandTracker()
    collector = DynamicCollector()

    language = "ASL"
    label = "J"

    collector.set_language(language)
    collector.set_label(label)

    auto_record = False
    next_recording = 0.0
    message = "Press R to start"

    cap = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_MSMF
    )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    window = "SignBridge Auto Dynamic Recorder"

    def count_samples():

        folder = (
            BASE_DIR /
            "dataset" /
            "dynamic" /
            language /
            label
        )

        return sum(
            1 for file in folder.glob("*.npy")
            if file.with_suffix(".json").exists()
        )

    try:

        if not cap.isOpened():

            print("ERROR: Camera not available")
            return

        cv2.namedWindow(
            window,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            window,
            1000,
            750
        )

        while True:

            success, frame = cap.read()

            if not success:

                print("Camera frame unavailable")
                break

            # Match existing dynamic collector
            frame = cv2.flip(frame, 1)

            frame, hands = tracker.detect(frame)

            now = time.monotonic()

            total = count_samples()

            if auto_record:

                if total >= TARGET:

                    auto_record = False

                    collector.cancel()

                    message = "TARGET COMPLETED"

                    print(
                        f"{label}: {total} samples completed"
                    )

                elif collector.recording:

                    saved_path = collector.update(hands)

                    if saved_path:

                        total = count_samples()

                        print(
                            f"{language} | {label} | "
                            f"{total}/{TARGET}"
                        )

                        next_recording = (
                            time.monotonic() + BREAK_TIME
                        )

                        message = "Saved - prepare next sign"

                    elif not collector.recording:

                        next_recording = (
                            time.monotonic() + BREAK_TIME
                        )

                        message = "Recording cancelled - retry"

                    else:

                        message = "RECORDING - perform sign"

                elif now < next_recording:

                    remaining = max(
                        0,
                        next_recording - now
                    )

                    message = (
                        f"Get ready: {remaining:.1f}s"
                    )

                elif len(hands) != 1 and language == "ASL":

                    message = "Show one hand to start"

                elif not hands:

                    message = "Show your hands"

                else:

                    collector.start()

                    if collector.recording:

                        message = "RECORDING - perform sign"

                    else:

                        auto_record = False

                        message = "Unable to start recording"

            # Dashboard

            frame = cv2.resize(
                frame,
                (1000, 750)
            )

            cv2.rectangle(
                frame,
                (0, 0),
                (1000, 210),
                (20, 20, 20),
                -1
            )

            def text(
                value,
                x,
                y,
                color=(255, 255, 255),
                size=0.7
            ):

                cv2.putText(
                    frame,
                    str(value),
                    (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    size,
                    color,
                    2,
                    cv2.LINE_AA
                )

            text(
                "SIGNBRIDGE AI - AUTO DYNAMIC RECORDER",
                20, 35,
                (255, 220, 50),
                0.85
            )

            text(
                f"Language: {language} | Sign: {label}",
                20, 75
            )

            text(
                f"Sequences: {total}/{TARGET}",
                20, 110
            )

            frames = len(collector.frames)

            text(
                f"Recording frames: {frames}/30",
                20, 145
            )

            text(
                message,
                20, 180,
                (100, 255, 100)
            )

            # Dataset progress bar

            cv2.rectangle(
                frame,
                (20, 190),
                (980, 205),
                (70, 70, 70),
                -1
            )

            width = int(
                960 * min(total / TARGET, 1.0)
            )

            cv2.rectangle(
                frame,
                (20, 190),
                (20 + width, 205),
                (0, 220, 100),
                -1
            )

            if collector.recording:

                text(
                    "REC",
                    870, 255,
                    (0, 0, 255),
                    1.2
                )

            # Footer

            cv2.rectangle(
                frame,
                (0, 660),
                (1000, 750),
                (20, 20, 20),
                -1
            )

            text(
                "1: ASL | 2: ISL | L: Label",
                20, 695,
                size=0.65
            )

            text(
                "R: Auto Start | C: Stop | Q: Quit",
                20, 730,
                size=0.65
            )

            cv2.imshow(window, frame)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

            elif key in [ord("1"), ord("2")]:

                auto_record = False

                collector.cancel()

                language = (
                    "ASL" if key == ord("1")
                    else "ISL"
                )

                collector.set_language(language)

                label = "J" if language == "ASL" else "OTHER"

                collector.set_label(label)

                message = "Language selected"

            elif key == ord("l"):

                auto_record = False

                collector.cancel()

                new_label = input(
                    "Enter sign label: "
                ).strip().upper()

                allowed = ["J", "Z", "OTHER"]

                if new_label in allowed:

                    label = new_label

                    collector.set_label(label)

                    message = "Label selected"

                else:

                    message = "Use J, Z or OTHER"

            elif key == ord("r"):

                if total >= TARGET:

                    message = "Target already completed"

                else:

                    collector.cancel()

                    auto_record = True

                    next_recording = (
                        time.monotonic() + BREAK_TIME
                    )

                    message = "Get ready"

            elif key == ord("c"):

                auto_record = False

                collector.cancel()

                message = "Auto recording stopped"

    finally:

        collector.cancel()
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()

        print("Automatic recorder closed")


if __name__ == "__main__":

    main()
