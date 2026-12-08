
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import numpy as np
import tensorflow as tf

from tensorflow.keras import layers, models


SEQUENCE_LENGTH = 30

MAX_HANDS = 2

LANDMARKS_PER_HAND = 21

COORDINATES = 3

FEATURES = (
    MAX_HANDS
    * LANDMARKS_PER_HAND
    * COORDINATES
)


def build_lstm(
    num_classes,
    sequence_length=SEQUENCE_LENGTH,
    features=FEATURES
):

    if num_classes < 2:

        raise ValueError(
            "At least two classes are required."
        )

    model = models.Sequential([

        layers.Input(
            shape=(sequence_length, features)
        ),

        layers.Masking(
            mask_value=0.0
        ),

        layers.LSTM(
            64,
            return_sequences=True
        ),

        layers.LayerNormalization(),

        layers.Dropout(0.2),

        layers.LSTM(
            128,
            return_sequences=True
        ),

        layers.LayerNormalization(),

        layers.Dropout(0.3),

        layers.LSTM(
            64,
            return_sequences=False
        ),

        layers.Dense(
            128,
            activation="relu"
        ),

        layers.Dropout(0.3),

        layers.Dense(
            64,
            activation="relu"
        ),

        layers.Dense(
            num_classes,
            activation="softmax"
        )

    ], name="SignBridge_Dynamic_LSTM")

    model.compile(

        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001,
            clipnorm=1.0
        ),

        loss="sparse_categorical_crossentropy",

        metrics=["accuracy"]

    )

    return model


if __name__ == "__main__":

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("DYNAMIC LSTM ARCHITECTURE")
    print("=" * 50)

    print("Sequence length:", SEQUENCE_LENGTH)

    print("Maximum hands:", MAX_HANDS)

    print("Landmarks per hand:", LANDMARKS_PER_HAND)

    print("Features per frame:", FEATURES)

    model = build_lstm(
        num_classes=5
    )

    model.summary()

    # Generate synthetic test sequences

    dummy_input = np.random.default_rng(42).random(
        (2, SEQUENCE_LENGTH, FEATURES)
    ).astype(np.float32)

    predictions = model(
        dummy_input,
        training=False
    ).numpy()

    print("\nInput shape:", dummy_input.shape)

    print("Output shape:", predictions.shape)

    assert predictions.shape == (2, 5)

    assert np.isfinite(predictions).all()

    assert np.allclose(
        predictions.sum(axis=1),
        1.0,
        atol=1e-5
    )

    print("\nPrediction shape test: PASSED")

    print("Probability test: PASSED")

    print("\nAll LSTM architecture tests passed!")

    print("Dynamic LSTM model is ready!")
