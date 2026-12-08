
import cv2
import time
import numpy as np

from config import CAMERA_INDEX
from core.hand_tracker import HandTracker
from core.hybrid_engine import HybridEngine
from core.sentence_builder import SentenceBuilder
from core.speech_engine import SpeechEngine
from core.database import Database


def text(
    image,
    value,
    x,
    y,
    size=0.6,
    color=(230, 230, 230),
    thickness=1
):

    cv2.putText(
        image,
        str(value),
        (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        size,
        color,
        thickness,
        cv2.LINE_AA
    )


def main():

    tracker = HandTracker()
    engine = HybridEngine()
    builder = SentenceBuilder()
    speech = SpeechEngine()
    database = Database()

    engine.set_language("ASL")
    engine.set_mode("LANDMARK")

    mirror = False
    flip = False

    threshold = 0.65

    cap = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_MSMF
    )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    previous_time = time.monotonic()
    fps = 0.0

    dynamic_locked = False
    release_started = None

    message = "System ready"

    def reset_tracking():

        nonlocal dynamic_locked
        nonlocal release_started

        engine.reset()
        builder.reset_tracking()

        dynamic_locked = False
        release_started = None

    try:

        if not cap.isOpened():

            print("ERROR: Camera not available")
            return

        while True:

            success, frame = cap.read()

            if not success:

                print("Camera frame unavailable")
                break

            if mirror:

                frame = cv2.flip(frame, 1)

            clean_frame = frame.copy()

            frame, hands = tracker.detect(frame)

            result = engine.predict(
                clean_frame,
                hands
            )

            now = time.monotonic()

            elapsed = max(
                now - previous_time,
                0.001
            )

            fps = fps * 0.9 + (
                1 / elapsed
            ) * 0.1

            previous_time = now

            # Sentence recognition

            if result.get("type") == "dynamic":

                if not hands:

                    if release_started is None:

                        release_started = now

                    elif now - release_started >= 0.4:

                        dynamic_locked = False

                else:

                    release_started = None

                if (
                    result.get("accepted")
                    and not dynamic_locked
                ):

                    builder.add_sign(
                        result["sign"]
                    )

                    dynamic_locked = True

            
            else:

                if not hands:

                    if release_started is None:

                        release_started = now

                    elif now - release_started >= 0.4:

                        dynamic_locked = False

                else:

                    release_started = None

                builder.update(result)


            # Resize camera preview

            camera = cv2.resize(
                frame,
                (960, 540)
            )

            # Dashboard

            dashboard = np.zeros(
                (800, 1360, 3),
                dtype=np.uint8
            )

            dashboard[:] = (20, 15, 12)

            dashboard[70:610, 0:960] = camera

            cv2.rectangle(
                dashboard,
                (970, 70),
                (1350, 610),
                (40, 30, 25),
                -1
            )

            text(
                dashboard,
                "SIGNBRIDGE AI PRO",
                20, 40,
                1.0,
                (255, 220, 50),
                2
            )

            text(
                dashboard,
                "HYBRID RECOGNITION SYSTEM",
                850, 40,
                0.65
            )

            # Right information panel

            text(
                dashboard,
                f"Language: {engine.language}",
                990, 105
            )

            text(
                dashboard,
                f"Model: {result.get('source_model', engine.get_model_name())}",
                990, 140
            )

            text(
                dashboard,
                f"FPS: {fps:.1f}",
                990, 175,
                color=(100, 255, 100)
            )

            text(
                dashboard,
                f"Hands detected: {len(hands)}",
                990, 210
            )

            ready = engine.is_ready()

            text(
                dashboard,
                "MODEL READY" if ready
                else "MODEL NOT TRAINED",
                990, 245,
                color=(100, 255, 100)
                if ready else (0, 180, 255)
            )

            sign = result.get(
                "sign",
                "Unknown"
            )

            confidence = float(
                result.get("confidence", 0)
            )

            accepted = result.get(
                "accepted",
                False
            )

            text(
                dashboard,
                "PREDICTED SIGN",
                990, 285,
                0.6
            )

            text(
                dashboard,
                sign,
                990, 345,
                1.5,
                (100, 255, 100)
                if accepted else (0, 180, 255),
                2
            )

            text(
                dashboard,
                f"Confidence: {confidence:.1f}%",
                990, 380
            )

            cv2.rectangle(
                dashboard,
                (990, 395),
                (1325, 410),
                (70, 70, 70),
                -1
            )

            bar_width = int(
                335 * min(
                    max(confidence, 0),
                    100
                ) / 100
            )

            cv2.rectangle(
                dashboard,
                (990, 395),
                (990 + bar_width, 410),
                (100, 255, 100)
                if accepted else (0, 180, 255),
                -1
            )

            text(
                dashboard,
                "TOP 3 PREDICTIONS",
                990, 445,
                color=(255, 220, 50)
            )

            predictions = result.get(
                "top_predictions",
                []
            )

            for index, prediction in enumerate(
                predictions[:3]
            ):

                if isinstance(prediction, dict):

                    label = prediction.get(
                        "sign", "?"
                    )

                    score = prediction.get(
                        "confidence", 0
                    )

                elif isinstance(
                    prediction,
                    (list, tuple)
                ) and len(prediction) >= 2:

                    label, score = prediction[:2]

                else:

                    continue

                text(
                    dashboard,
                    f"{label}: {float(score):.1f}%",
                    990,
                    480 + index * 30
                )

            text(
                dashboard,
                f"RF threshold: {threshold*100:.0f}%",
                990, 590,
                0.5
            )

            # Sentence panel

            text(
                dashboard,
                "RECOGNIZED SENTENCE",
                20, 645,
                color=(255, 220, 50)
            )

            sentence = builder.get_text()

            text(
                dashboard,
                sentence[-75:] or "Waiting for signs...",
                20, 680,
                0.85,
                (100, 255, 100),
                2
            )

            text(
                dashboard,
                f"Status: {result.get('status', '')}",
                20, 710,
                0.5
            )

            text(
                dashboard,
                message[:90],
                650, 710,
                0.5,
                (0, 220, 255)
            )

            # Keyboard controls

            text(
                dashboard,
                "1: ASL | 2: ISL | 3: CNN | 4: RF | 5: LSTM | 6: AUTO",
                20, 740,
                0.55
            )

            text(
                dashboard,
                "S: Space | B: Backspace | C: Clear | V: Speak | H: Save | Q: Quit",
                20, 765,
                0.55
            )

            text(
                dashboard,
                f"M: Mirror {mirror} | F: Flip {flip} | +/-: RF Threshold",
                20, 790,
                0.55
            )

            cv2.imshow(
                "SignBridge AI Pro - Hybrid",
                dashboard
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

            elif key in [ord("1"), ord("2")]:

                language = (
                    "ASL" if key == ord("1")
                    else "ISL"
                )

                if builder.get_text():

                    message = "Save or clear sentence first"

                else:

                    engine.set_language(language)
                    reset_tracking()

                    message = f"Language: {language}"

            
            elif key == ord("3"):

                engine.set_mode("STATIC")

                mirror = True
                flip = False

                engine.set_orientation(False)
                reset_tracking()

                message = "CNN selected"

            elif key == ord("4"):

                engine.set_mode("LANDMARK")

                mirror = False
                flip = False

                engine.set_orientation(False)
                reset_tracking()

                message = "Random Forest selected"

            elif key == ord("5"):

                engine.set_mode("DYNAMIC")

                mirror = True
                flip = False

                engine.set_orientation(False)
                reset_tracking()

                message = (
                    "LSTM selected"
                    if engine.is_ready()
                    else "LSTM training pending"
                )

            
            elif key == ord("6"):

                engine.set_mode("AUTO")

                mirror = False
                flip = False

                engine.set_orientation(False)

                reset_tracking()

                message = "Intelligent AUTO mode selected"



            elif key == ord("s"):

                builder.add_space()

            elif key == ord("b"):

                builder.backspace()

            elif key == ord("c"):

                builder.clear()
                reset_tracking()

                message = "Sentence cleared"

            elif key == ord("v"):

                sentence = builder.get_text()

                if sentence:

                    queued = speech.speak(sentence)

                    message = (
                        "Speech queued"
                        if queued
                        else "Speech unavailable"
                    )

            elif key == ord("h"):

                sentence = builder.get_text()

                if sentence.strip():

                    saved_id = database.save_sentence(
                        engine.language,
                        sentence
                    )

                    if saved_id:

                        builder.clear()
                        reset_tracking()

                        message = "Sentence saved"

            
            elif key == ord("m"):

                if engine.mode == "AUTO":

                    message = "AUTO manages orientation"

                else:

                    mirror = not mirror

                    reset_tracking()

            elif key == ord("f"):

                if engine.mode == "AUTO":

                    message = "AUTO manages orientation"

                else:

                    flip = not flip

                    engine.set_orientation(flip)

                    reset_tracking()


            elif key in [ord("+"), ord("=")]:

                threshold = min(
                    0.95,
                    round(threshold + 0.05, 2)
                )

                engine.set_landmark_threshold(
                    threshold
                )

                reset_tracking()

            elif key == ord("-"):

                threshold = max(
                    0.50,
                    round(threshold - 0.05, 2)
                )

                engine.set_landmark_threshold(
                    threshold
                )

                reset_tracking()

    finally:

        cap.release()
        cv2.destroyAllWindows()

        engine.dynamic_predictor.close()

        tracker.close()
        speech.close()


if __name__ == "__main__":

    main()
