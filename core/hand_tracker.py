
import cv2
import mediapipe as mp
import numpy as np

from config import (
    MAX_HANDS,
    DETECTION_CONFIDENCE,
    TRACKING_CONFIDENCE
)


class HandTracker:

    def __init__(
        self,
        static_image_mode=False,
        detection_confidence=DETECTION_CONFIDENCE,
        tracking_confidence=TRACKING_CONFIDENCE
    ):

        self.mp_hands = mp.solutions.hands

        self.hands = self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=MAX_HANDS,
            model_complexity=1,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence
        )

        self.drawer = mp.solutions.drawing_utils

        self.styles = mp.solutions.drawing_styles

    def detect(self, frame, draw=True):

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        rgb.flags.writeable = False

        results = self.hands.process(rgb)

        detected_hands = []

        if results.multi_hand_landmarks:

            height, width = frame.shape[:2]

            for index, landmarks in enumerate(
                results.multi_hand_landmarks
            ):

                label = "Unknown"

                if results.multi_handedness:

                    label = (
                        results.multi_handedness[index]
                        .classification[0].label
                    )

                points = []
                pixel_points = []

                for landmark in landmarks.landmark:

                    points.append([
                        landmark.x,
                        landmark.y,
                        landmark.z
                    ])

                    pixel_points.append([
                        int(landmark.x * width),
                        int(landmark.y * height)
                    ])

                pixels = np.array(pixel_points)

                x1 = max(
                    0,
                    int(pixels[:, 0].min()) - 20
                )

                y1 = max(
                    0,
                    int(pixels[:, 1].min()) - 20
                )

                x2 = min(
                    width,
                    int(pixels[:, 0].max()) + 20
                )

                y2 = min(
                    height,
                    int(pixels[:, 1].max()) + 20
                )

                detected_hands.append({
                    "label": label,
                    "landmarks": points,
                    "bbox": [x1, y1, x2, y2]
                })

                if draw:

                    self.drawer.draw_landmarks(
                        frame,
                        landmarks,
                        self.mp_hands.HAND_CONNECTIONS,
                        self.styles
                        .get_default_hand_landmarks_style(),
                        self.styles
                        .get_default_hand_connections_style()
                    )

                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        (0, 255, 100),
                        2
                    )

                    cv2.putText(
                        frame,
                        label,
                        (x1, max(25, y1 - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 100),
                        2
                    )

        return frame, detected_hands

    def close(self):

        self.hands.close()
