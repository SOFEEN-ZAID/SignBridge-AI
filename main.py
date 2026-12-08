
import cv2
import time

from config import (
    PROJECT_NAME,
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT
)

from core.hand_tracker import HandTracker

from core.dataset_collector import DatasetCollector


def main():

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("ASL + ISL Recognition System")
    print("=" * 50)

    tracker = HandTracker()

    collector = DatasetCollector()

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

        print("ERROR: Camera not available.")

        cap.release()
        tracker.close()

        return

    previous_time = time.perf_counter()

    fps = 0

    status = "Hand tracking ready"

    sample_count = 0

    print("\nKeyboard Controls")
    print("1 - ASL Mode")
    print("2 - ISL Mode")
    print("L - Set Sign Label")
    print("S - Save Training Sample")
    print("Q - Exit")

    try:

        while True:

            success, frame = cap.read()

            if not success:

                print("Unable to read camera.")

                break

            frame = cv2.flip(frame, 1)

            clean_frame = frame.copy()

            frame, hands = tracker.detect(frame)

            current_time = time.perf_counter()

            elapsed = current_time - previous_time

            previous_time = current_time

            if elapsed > 0:

                current_fps = 1 / elapsed

                fps = (
                    0.9 * fps
                    + 0.1 * current_fps
                )

            height, width = frame.shape[:2]

            # Header

            cv2.rectangle(
                frame,
                (0, 0),
                (width, 75),
                (25, 20, 35),
                -1
            )

            cv2.putText(
                frame,
                PROJECT_NAME,
                (20, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (255, 180, 100),
                2
            )

            cv2.putText(
                frame,
                "ASL + ISL | DAY 1",
                (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (220, 220, 220),
                1
            )

            # Status panel

            panel_width = min(300, width - 10)

            cv2.rectangle(
                frame,
                (10, 90),
                (panel_width, 300),
                (25, 20, 35),
                -1
            )

            information = [
                f"Mode: {collector.language}",
                f"Hands: {len(hands)} / 2",
                f"Landmarks: {len(hands) * 21}",
                f"FPS: {fps:.1f}",
                f"Label: {collector.label or 'Not set'}",
                f"Samples: {sample_count}"
            ]

            for index, text in enumerate(
                information
            ):

                cv2.putText(
                    frame,
                    text,
                    (20, 120 + index * 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    1
                )

            # Footer

            cv2.rectangle(
                frame,
                (0, height - 75),
                (width, height),
                (25, 20, 35),
                -1
            )

            cv2.putText(
                frame,
                status,
                (15, height - 45),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (100, 255, 100),
                2
            )

            cv2.putText(
                frame,
                "1: ASL | 2: ISL | L: Label | S: Save | Q: Exit",
                (15, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (230, 230, 230),
                1
            )

            cv2.imshow(
                PROJECT_NAME,
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("1"):

                collector.set_language("ASL")

                sample_count = 0

                status = "ASL mode selected"

            elif key == ord("2"):

                collector.set_language("ISL")

                sample_count = 0

                status = "ISL mode selected"

            elif key == ord("l"):

                print(
                    f"\nCurrent mode: {collector.language}"
                )

                label = input(
                    "Enter sign label: "
                )

                try:

                    collector.set_label(label)

                    sample_count = (
                        collector.count_samples()
                    )

                    status = (
                        f"Label selected: {collector.label}"
                    )

                except ValueError:

                    status = "Invalid label"

                previous_time = time.perf_counter()

            elif key == ord("s"):

                if collector.label is None:

                    status = "Press L to set a label"

                elif not hands:

                    status = "No hands detected"

                elif collector.save_sample(
                    clean_frame,
                    hands
                ):

                    sample_count = (
                        collector.count_samples()
                    )

                    status = (
                        f"Sample saved: {sample_count}"
                    )

                    print(
                        collector.language,
                        collector.label,
                        sample_count
                    )

                else:

                    status = "Unable to save sample"

            elif key == ord("q"):

                break

    finally:

        cap.release()

        tracker.close()

        cv2.destroyAllWindows()

        print("\nSignBridge AI closed successfully.")


if __name__ == "__main__":
    main()
