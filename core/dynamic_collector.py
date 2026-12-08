
import re
import json
import time
import uuid
import numpy as np

from pathlib import Path
from datetime import datetime

from core.landmark_extractor import LandmarkExtractor


BASE_DIR = Path(__file__).resolve().parent.parent

DYNAMIC_DIR = BASE_DIR / "dataset" / "dynamic"

SEQUENCE_LENGTH = 30

SAMPLE_FPS = 15


class DynamicCollector:

    def __init__(self):

        self.language = "ASL"

        self.label = None

        self.recording = False

        self.frames = []

        self.last_sample_time = None

        self.started_at = None

        self.extractor = LandmarkExtractor()

        self.status = "Ready"

        for language in ["ASL", "ISL"]:

            (DYNAMIC_DIR / language).mkdir(
                parents=True,
                exist_ok=True
            )

    def set_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError("Invalid language")

        self.cancel()

        self.language = language

        self.label = None

    def set_label(self, label):

        label = label.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9_-]{1,30}",
            label
        ):

            raise ValueError("Invalid sign label")

        self.cancel()

        self.label = label

    def get_folder(self):

        if self.label is None:

            return None

        folder = (
            DYNAMIC_DIR
            / self.language
            / self.label
        )

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        return folder

    def count_samples(self):

        folder = self.get_folder()

        if folder is None:

            return 0

        return sum(
            1 for path in folder.glob("*.npy")
            if path.with_suffix(".json").exists()
        )

    def start(self):

        if self.label is None:

            self.status = "Select a sign label first"

            return False

        self.frames = []

        self.last_sample_time = None

        self.started_at = time.monotonic()

        self.recording = True

        self.status = "Recording"

        return True

    def update(self, hands):

        if not self.recording:

            return None

        now = time.monotonic()

        if now - self.started_at > 5:

            self.cancel()

            self.status = "Recording timed out"

            return None

        if self.last_sample_time is not None:

            elapsed = now - self.last_sample_time

            if elapsed < 1 / SAMPLE_FPS:

                return None

            if elapsed > 0.2:

                self.cancel()

                self.status = "Frame gap too large"

                return None

        features = self.extractor.extract(hands)

        if not np.any(features):

            self.cancel()

            self.status = "Hand lost - try again"

            return None

        self.last_sample_time = now

        self.frames.append(features)

        if len(self.frames) >= SEQUENCE_LENGTH:

            return self.save_sequence()

        return None

    def save_sequence(self):

        sequence = np.asarray(
            self.frames,
            dtype=np.float32
        )

        if sequence.shape != (30, 126):

            self.cancel()

            self.status = "Invalid sequence"

            return None

        if not np.isfinite(sequence).all():

            self.cancel()

            self.status = "Invalid landmarks"

            return None

        folder = self.get_folder()

        sample_id = uuid.uuid4().hex

        sequence_path = folder / f"{sample_id}.npy"

        metadata_path = folder / f"{sample_id}.json"

        metadata = {

            "sample_id": sample_id,

            "language": self.language,

            "label": self.label,

            "frames": SEQUENCE_LENGTH,

            "features": 126,

            "target_fps": SAMPLE_FPS,

            "created_at": datetime.now().isoformat(),

            "preprocessing_version": 1

        }

        try:

            np.save(
                sequence_path,
                sequence,
                allow_pickle=False
            )

            with open(
                metadata_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    metadata,
                    file,
                    indent=4
                )

        except OSError:

            sequence_path.unlink(missing_ok=True)

            metadata_path.unlink(missing_ok=True)

            self.cancel()

            self.status = "Unable to save sequence"

            return None

        self.recording = False

        self.status = "Sequence saved successfully"

        self.frames = []

        return str(sequence_path)

    def cancel(self):

        self.recording = False

        self.frames = []

        self.last_sample_time = None

        self.started_at = None

        self.status = "Ready"

    def get_progress(self):

        return round(
            len(self.frames)
            / SEQUENCE_LENGTH
            * 100,
            2
        )

    def get_status(self):

        return {

            "language": self.language,

            "label": self.label,

            "recording": self.recording,

            "frames": len(self.frames),

            "required_frames": SEQUENCE_LENGTH,

            "progress": self.get_progress(),

            "samples": self.count_samples(),

            "status": self.status

        }



if __name__ == "__main__":

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("DYNAMIC DATASET COLLECTOR")
    print("=" * 50)

    collector = DynamicCollector()

    collector.set_language("ASL")
    collector.set_label("TEST")

    assert collector.start()

    print("Recording initialization: PASSED")

    rng = np.random.default_rng(42)

    saved_path = None

    start_time = time.monotonic()

    while collector.recording:

        hand = {
            "label": "Right",

            "landmarks": rng.random(
                (21, 3)
            ).tolist()
        }

        result = collector.update([hand])

        if result is not None:

            saved_path = result

            break

        print(
            f"Recording: {len(collector.frames)}/30",
            end="\r"
        )

        if time.monotonic() - start_time > 6:

            break

        time.sleep(0.075)

    print()

    if saved_path is None:

        raise RuntimeError(
            f"Recording failed: {collector.status}"
        )

    print("Sequence recording: PASSED")

    sequence = np.load(
        saved_path,
        allow_pickle=False
    )

    print("Saved sequence shape:", sequence.shape)

    assert sequence.shape == (30, 126)

    assert np.isfinite(sequence).all()

    print("Sequence validation: PASSED")

    metadata_path = Path(saved_path).with_suffix(".json")

    assert metadata_path.exists()

    print("Metadata storage: PASSED")

    Path(saved_path).unlink()

    metadata_path.unlink()

    collector.start()

    collector.update([])

    assert not collector.recording

    print("Missing hand detection: PASSED")

    print("\nAll dynamic collector tests passed!")

    print("Dynamic dataset collector is ready!")
