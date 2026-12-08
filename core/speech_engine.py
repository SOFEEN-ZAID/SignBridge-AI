
import threading
import queue
import time

import pythoncom
import win32com.client


class SpeechEngine:

    def __init__(self, rate=160, volume=1.0):

        self.rate = rate
        self.volume = volume
        self.voice_id = None

        self.enabled = True
        self.speaking = False
        self.closed = False
        self.ready = False
        self.error = None

        self.voices = []
        self.last_spoken = ""
        self.completed_count = 0

        self.speech_queue = queue.Queue(maxsize=10)

        self.ready_event = threading.Event()

        self.worker = threading.Thread(
            target=self._speech_worker,
            daemon=True
        )

        self.worker.start()

    # Windows native speech worker

    def _speech_worker(self):

        engine = None

        pythoncom.CoInitialize()

        try:

            engine = win32com.client.Dispatch(
                "SAPI.SpVoice"
            )

            available_voices = engine.GetVoices()

            self.voices = []

            for index in range(
                available_voices.Count
            ):

                voice = available_voices.Item(index)

                self.voices.append({
                    "id": voice.Id,
                    "name": voice.GetDescription()
                })

            self.ready = True

            print("[SPEECH] Windows SAPI5 ready")

        except Exception as error:

            self.error = str(error)

            print("[SPEECH ERROR]", error)

        finally:

            self.ready_event.set()

        try:

            if not self.ready:

                return

            while not self.closed:

                try:

                    text = self.speech_queue.get(
                        timeout=0.2
                    )

                except queue.Empty:

                    continue

                try:

                    if text is None:

                        break

                    if not self.enabled or self.closed:

                        continue

                    self.speaking = True
                    self.error = None

                    # Convert normal speech rate
                    # into Windows SAPI rate.

                    sapi_rate = round(
                        (self.rate - 160) / 20
                    )

                    engine.Rate = max(
                        -10, min(10, sapi_rate)
                    )

                    engine.Volume = int(
                        self.volume * 100
                    )

                    if self.voice_id is not None:

                        for index in range(
                            available_voices.Count
                        ):

                            voice = (
                                available_voices.Item(index)
                            )

                            if voice.Id == self.voice_id:

                                engine.Voice = voice

                                break

                    print("[SPEAKING]", text)

                    # Synchronous speech inside
                    # the background worker.
                    # Flag 16 treats input as plain text.

                    engine.Speak(text, 16)

                    self.last_spoken = text

                    self.completed_count += 1

                    print("[SPEECH] Completed")

                except Exception as error:

                    self.error = str(error)

                    print("[SPEECH ERROR]", error)

                finally:

                    self.speaking = False

                    self.speech_queue.task_done()

        finally:

            self.ready = False
            self.speaking = False

            engine = None

            pythoncom.CoUninitialize()

    # Add sentence to speech queue

    def speak(self, text):

        text = str(text).strip()

        if (
            not text
            or not self.enabled
            or not self.ready
            or self.closed
        ):

            return False

        try:

            self.speech_queue.put_nowait(text)

            print("[SPEECH] Queued:", text)

            return True

        except queue.Full:

            print("[SPEECH] Queue is full")

            return False

    # Speech speed

    def set_rate(self, rate):

        self.rate = max(
            80, min(250, int(rate))
        )

    # Speech volume

    def set_volume(self, volume):

        self.volume = max(
            0.0, min(1.0, float(volume))
        )

    # Available Windows voices

    def get_voices(self):

        return self.voices.copy()

    def set_voice(self, index):

        if 0 <= index < len(self.voices):

            self.voice_id = self.voices[index]["id"]

            return True

        return False

    # Enable or disable speech

    def set_enabled(self, enabled):

        self.enabled = bool(enabled)

        if not self.enabled:

            self.clear_queue()

    def toggle(self):

        self.set_enabled(not self.enabled)

        return self.enabled

    # Clear pending speech

    def clear_queue(self):

        while True:

            try:

                self.speech_queue.get_nowait()

                self.speech_queue.task_done()

            except queue.Empty:

                break

    # Speech engine status

    def get_status(self):

        return {

            "ready": self.ready,

            "enabled": self.enabled,

            "speaking": self.speaking,

            "rate": self.rate,

            "volume": self.volume,

            "pending": self.speech_queue.qsize(),

            "last_spoken": self.last_spoken,

            "completed_count": self.completed_count,

            "error": self.error

        }

    # Close speech engine

    def close(self):

        if self.closed:

            return

        self.closed = True

        self.clear_queue()

        if self.worker.is_alive():

            self.worker.join(timeout=10)


# Repeated speech testing

if __name__ == "__main__":

    print("=" * 55)
    print("SIGNBRIDGE AI PRO")
    print("WINDOWS NATIVE SPEECH ENGINE")
    print("=" * 55)

    speech = SpeechEngine()

    try:

        speech.ready_event.wait(timeout=15)

        if not speech.ready:

            raise RuntimeError(
                speech.error or
                "Speech initialization failed"
            )

        print("\nAvailable voices:")

        for index, voice in enumerate(
            speech.get_voices()
        ):

            print(index, "-", voice["name"])

        sentences = [

            "Welcome to SignBridge AI Pro.",

            "Hello world.",

            "Hello world.",

            "Testing repeated speech.",

            "Speech engine test complete."

        ]

        print("\nTesting five speech requests...\n")

        for sentence in sentences:

            if not speech.speak(sentence):

                raise RuntimeError(
                    "Could not queue speech"
                )

        deadline = time.monotonic() + 60

        while speech.completed_count < len(sentences):

            if speech.error:

                raise RuntimeError(speech.error)

            if time.monotonic() >= deadline:

                raise TimeoutError(
                    "Speech test timed out"
                )

            time.sleep(0.1)

        print("\n" + "=" * 55)

        print("ALL FIVE SPEECH TESTS PASSED")

        print("REPEATED SPEECH WORKING")

        print("=" * 55)

    finally:

        speech.close()
