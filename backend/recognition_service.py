
import cv2
import numpy as np
import threading
import time

from core.hand_tracker import HandTracker
from core.hybrid_engine import HybridEngine


class RecognitionService:

    def __init__(self):

        self.tracker = None
        self.engine = None

        self.lock = threading.RLock()

        self.language = "ASL"
        self.mode = "LANDMARK"

        self.last_frame_time = None

    def initialize(self):

        with self.lock:

            if self.tracker is None:
                self.tracker = HandTracker(
                    static_image_mode=False,
                    detection_confidence=0.5,
                    tracking_confidence=0.5
                )

            if self.engine is None:
                self.engine = HybridEngine()

                self.engine.set_language(
                    self.language
                )

                self.engine.set_mode(
                    self.mode
                )

                self.engine.set_orientation(False)

    def get_status(self):

        with self.lock:

            return {

                "initialized":
                    self.engine is not None,

                "language": self.language,

                "mode": self.mode,

                "supported_languages": [
                    "ASL", "ISL"
                ],

                "supported_modes": [
                    "STATIC",
                    "LANDMARK",
                    "DYNAMIC",
                    "AUTO"
                ]

            }

    def predict(
        self,
        image_bytes,
        language="ASL",
        mode="LANDMARK"
    ):

        language = language.upper()
        mode = mode.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError(
                "Invalid language"
            )

        if mode not in [
            "STATIC",
            "LANDMARK",
            "DYNAMIC",
            "AUTO"
        ]:

            raise ValueError(
                "Invalid recognition mode"
            )

        if language == "ISL" and mode == "DYNAMIC":

            raise ValueError(
                "ISL dynamic model is not trained"
            )

        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:

            raise ValueError(
                "Invalid image file"
            )

        height, width = frame.shape[:2]

        if height > 2160 or width > 3840:

            raise ValueError(
                "Image resolution is too large"
            )

        with self.lock:

            self.initialize()

            if (
                language != self.language
                or mode != self.mode
            ):

                self.engine.set_language(
                    language
                )

                self.engine.set_mode(mode)

                self.engine.reset()

                self.language = language
                self.mode = mode

            now = time.monotonic()

            if (
                self.last_frame_time is not None
                and now - self.last_frame_time > 1.0
            ):

                self.engine.reset()

            self.last_frame_time = now

            # Match desktop model orientation
            if mode in ["STATIC", "DYNAMIC"]:

                frame = cv2.flip(frame, 1)

            clean_frame = frame.copy()

            _, hands = self.tracker.detect(
                frame,
                draw=False
            )

            result = self.engine.predict(
                clean_frame,
                hands
            )

            predictions = []

            for item in result.get(
                "top_predictions", []
            ):

                predictions.append({

                    "sign": str(
                        item.get("sign", "Unknown")
                    ),

                    "confidence": float(
                        item.get("confidence", 0)
                    )

                })

            return {

                "success": True,

                "language": language,

                "mode": mode,

                "sign": str(
                    result.get("sign", "Unknown")
                ),

                "confidence": float(
                    result.get("confidence", 0)
                ),

                "accepted": bool(
                    result.get("accepted", False)
                ),

                "status": str(
                    result.get("status", "Waiting")
                ),

                "type": str(
                    result.get("type", "static")
                ),

                "source_model": str(
                    result.get(
                        "source_model",
                        result.get("model", mode)
                    )
                ),

                "model_ready": bool(
                    result.get("model_ready", False)
                ),

                "hands_detected": len(hands),

                "sequence_progress": int(
                    result.get(
                        "sequence_progress", 0
                    )
                ),

                "top_predictions": predictions

            }

    def reset(self):

        with self.lock:

            if self.engine is not None:

                self.engine.reset()

            self.last_frame_time = None

            return {
                "success": True,
                "message": "Recognition reset"
            }

    def close(self):

        with self.lock:

            if self.engine is not None:

                self.engine.close()
                self.engine = None

            if self.tracker is not None:

                self.tracker.close()
                self.tracker = None

            self.last_frame_time = None


recognition_service = RecognitionService()
