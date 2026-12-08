
import cv2
import time

from config import (
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT
)

from core.hand_tracker import HandTracker
from core.hybrid_engine import HybridEngine
from core.sentence_builder import SentenceBuilder
from core.speech_engine import SpeechEngine
from core.database import Database


BLUE = (255, 190, 50)
GREEN = (80, 230, 100)
WHITE = (255, 255, 255)
YELLOW = (0, 220, 255)
RED = (70, 70, 255)
DARK = (22, 17, 12)


def put_text(
    frame,
    text,
    x,
    y,
    scale=0.65,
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


def draw_dashboard(
    frame,
    engine,
    prediction,
    builder,
    speech,
    fps,
    hands,
    message
):

    height, width = frame.shape[:2]

    cv2.rectangle(
        frame,
        (0, 0),
        (width, 80),
        DARK,
        -1
    )

    put_text(
        frame,
        "SIGNBRIDGE AI PRO",
        20, 32, 0.9, BLUE, 2
    )

    put_text(
        frame,
        "Intelligent Sign Language Recognition",
        20, 62, 0.55
    )

    panel_width = min(340, width - 20)

    cv2.rectangle(
        frame,
        (10, 95),
        (panel_width, 370),
        DARK,
        -1
    )

    mode = engine.mode

    model_name = (
        "CNN" if mode == "STATIC"
        else "LSTM"
    )

    ready = engine.is_ready()

    confidence = float(
        prediction.get("confidence", 0)
    )

    sign = prediction.get(
        "sign", "Unknown"
    )

    accepted = prediction.get(
        "accepted", False
    )

    put_text(
        frame,
        f"Language: {engine.language}",
        25, 125, 0.65, BLUE
    )

    put_text(
        frame,
        f"Mode: {model_name}",
        25, 155
    )

    put_text(
        frame,
        f"Hands: {len(hands)}",
        25, 185
    )

    put_text(
        frame,
        f"FPS: {fps:.1f}",
        25, 215
    )

    put_text(
        frame,
        "Model: READY" if ready
        else "Model: NOT TRAINED",
        25, 245, 0.6,
        GREEN if ready else YELLOW
    )

    put_text(
        frame,
        f"Prediction: {sign}",
        25, 280, 0.7,
        GREEN if accepted else YELLOW,
        2
    )

    put_text(
        frame,
        f"Confidence: {confidence:.1f}%",
        25, 310, 0.6
    )

    bar_width = panel_width - 50

    cv2.rectangle(
        frame,
        (25, 325),
        (25 + bar_width, 342),
        (70, 70, 70),
        -1
    )

    filled = int(
        bar_width
        * max(0, min(confidence, 100))
        / 100
    )

    cv2.rectangle(
        frame,
        (25, 325),
        (25 + filled, 342),
        GREEN if accepted else YELLOW,
        -1
    )

    if mode == "DYNAMIC":

        progress = prediction.get(
            "sequence_progress", 0
        )

        put_text(
            frame,
            f"Movement buffer: {progress}%",
            25, 362, 0.45, BLUE
        )

    sentence = builder.get_text()

    footer_y = height - 160

    cv2.rectangle(
        frame,
        (0, footer_y),
        (width, height),
        DARK,
        -1
    )

    put_text(
        frame,
        "RECOGNIZED SENTENCE",
        20, footer_y + 25,
        0.55, BLUE
    )

    max_chars = max(
        10, (width - 40) // 17
    )

    display_text = sentence[-max_chars:]

    put_text(
        frame,
        display_text or "Waiting for signs...",
        20, footer_y + 60,
        0.85, WHITE, 2
    )

    voice_status = speech.get_status()

    voice_enabled = voice_status.get(
        "enabled", True
    )

    voice_ready = voice_status.get(
        "ready", False
    )

    voice_label = (
        "Unavailable" if not voice_ready
        else "ON" if voice_enabled
        else "OFF"
    )

    put_text(
        frame,
        f"Voice: {voice_label} | {message}",
        20, footer_y + 90,
        0.5, GREEN
    )

    put_text(
        frame,
        "1: ASL | 2: ISL | 3: CNN | 4: LSTM | S: Space | B: Backspace",
        20, footer_y + 120,
        0.48, WHITE
    )

    put_text(
        frame,
        "V: Speak | M: Mute | H: Save | U: Undo | C: Clear | R: Reload | Q: Quit",
        20, footer_y + 145,
        0.48, WHITE
    )

    return frame


def main():

    print("=" * 55)
    print("SIGNBRIDGE AI PRO")
    print("ADVANCED LIVE RECOGNITION")
    print("=" * 55)

    tracker = HandTracker()
    engine = HybridEngine()
    builder = SentenceBuilder()
    speech = SpeechEngine()
    database = Database()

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
        speech.close()

        return

    previous_time = time.perf_counter()

    fps = 0.0

    message = "System initialized"

    dynamic_locked = False

    release_started = None

    recognized_signs = 0

    confidence_sum = 0.0

    session_start = time.monotonic()


    def save_session():

        nonlocal recognized_signs
        nonlocal confidence_sum
        nonlocal session_start

        if recognized_signs > 0:

            database.save_session(
                engine.language,
                time.monotonic() - session_start,
                recognized_signs,
                confidence_sum / recognized_signs
            )

        recognized_signs = 0
        confidence_sum = 0.0
        session_start = time.monotonic()


    def save_sentence():

        text = builder.get_text().strip()

        if not text:

            return "Sentence is empty"

        database.save_sentence(
            engine.language,
            text
        )

        builder.save_sentence()

        return "Sentence saved"


    try:

        while True:

            success, frame = cap.read()

            if not success:

                print("Camera frame unavailable.")

                break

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

            prediction = engine.predict(
                clean_frame,
                hands
            )

            old_text = builder.get_text()

            if engine.mode == "STATIC":

                builder.update(prediction)

            else:

                if not hands:

                    if release_started is None:

                        release_started = (
                            time.monotonic()
                        )

                    elif (
                        time.monotonic()
                        - release_started >= 0.4
                    ):

                        dynamic_locked = False

                else:

                    release_started = None

                if (
                    prediction.get("accepted")
                    and not dynamic_locked
                ):

                    builder.add_sign(
                        prediction["sign"]
                    )

                    dynamic_locked = True

            if builder.get_text() != old_text:

                recognized_signs += 1

                confidence_sum += float(
                    prediction.get("confidence", 0)
                )

                message = (
                    "Recognized: "
                    + prediction.get("sign", "")
                )

            frame = draw_dashboard(
                frame,
                engine,
                prediction,
                builder,
                speech,
                fps,
                hands,
                message
            )

            cv2.imshow(
                "SignBridge AI Pro",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

            elif key in [ord("1"), ord("2")]:

                new_language = (
                    "ASL" if key == ord("1")
                    else "ISL"
                )

                if new_language != engine.language:

                    if builder.get_text().strip():

                        message = (
                            "Save or clear sentence first"
                        )

                    else:

                        save_session()

                        engine.set_language(
                            new_language
                        )

                        builder.reset_tracking()

                        dynamic_locked = False

                        release_started = None

                        message = (
                            f"Language: {new_language}"
                        )

            elif key == ord("3"):

                engine.set_mode("STATIC")

                builder.reset_tracking()

                dynamic_locked = False

                message = "CNN mode selected"

            elif key == ord("4"):

                engine.set_mode("DYNAMIC")

                builder.reset_tracking()

                dynamic_locked = False

                release_started = None

                message = "LSTM mode selected"

            elif key == ord("s"):

                builder.add_space()

                message = "Space added"

            elif key == ord("b"):

                builder.backspace()

                message = "Backspace"

            elif key == ord("u"):

                builder.undo()

                message = "Undo completed"

            elif key == ord("c"):

                builder.clear()

                engine.reset()

                dynamic_locked = False

                message = "Sentence cleared"

            elif key == ord("v"):

                text = builder.get_text().strip()

                if not text:

                    message = "Nothing to speak"

                elif speech.speak(text):

                    message = "Speech queued"

                else:

                    message = "Speech unavailable"

            elif key == ord("m"):

                speech.toggle()

                message = "Voice setting changed"

            elif key == ord("h"):

                message = save_sentence()

                engine.reset()

                builder.reset_tracking()

                dynamic_locked = False

            elif key == ord("r"):

                engine.reload_models()

                builder.reset_tracking()

                dynamic_locked = False

                message = "Models reloaded"

    finally:

        try:

            save_session()

        finally:

            cap.release()

            tracker.close()

            speech.close()

            cv2.destroyAllWindows()

        print("SignBridge AI Pro closed.")


if __name__ == "__main__":

    main()
