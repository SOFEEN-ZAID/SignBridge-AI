
import cv2
import numpy as np
from pathlib import Path

IMAGE_SIZE = 128

VALID_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}


def preprocess_frame(frame, image_size=IMAGE_SIZE):

    if frame is None or frame.size == 0:
        return None

    height, width = frame.shape[:2]

    scale = image_size / max(height, width)

    new_width = max(1, int(width * scale))
    new_height = max(1, int(height * scale))

    resized = cv2.resize(
        frame,
        (new_width, new_height),
        interpolation=cv2.INTER_AREA
    )

    canvas = np.zeros(
        (image_size, image_size, 3),
        dtype=np.uint8
    )

    x = (image_size - new_width) // 2
    y = (image_size - new_height) // 2

    canvas[
        y:y + new_height,
        x:x + new_width
    ] = resized

    rgb_image = cv2.cvtColor(
        canvas,
        cv2.COLOR_BGR2RGB
    )

    return rgb_image


def preprocess_image(image_path):

    frame = cv2.imread(str(image_path))

    return preprocess_frame(frame)


def prepare_prediction(frame):

    image = preprocess_frame(frame)

    if image is None:
        return None

    return np.expand_dims(
        image.astype(np.float32),
        axis=0
    )


def is_valid_image(image_path):

    path = Path(image_path)

    if path.suffix.lower() not in VALID_EXTENSIONS:
        return False

    image = cv2.imread(str(path))

    return image is not None


if __name__ == "__main__":

    print("=" * 45)
    print("SIGNBRIDGE AI PRO")
    print("IMAGE PREPROCESSING ENGINE")
    print("=" * 45)

    test_image = np.zeros(
        (480, 640, 3),
        dtype=np.uint8
    )

    processed = preprocess_frame(test_image)

    prediction_input = prepare_prediction(
        test_image
    )

    print("Original shape:", test_image.shape)
    print("Processed shape:", processed.shape)
    print("Prediction shape:", prediction_input.shape)

    assert processed.shape == (128, 128, 3)
    assert prediction_input.shape == (1, 128, 128, 3)

    print("\nAll preprocessing tests passed!")
    print("Preprocessing engine is ready!")
