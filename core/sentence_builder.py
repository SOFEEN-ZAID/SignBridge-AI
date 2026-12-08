
import time

from datetime import datetime


class SentenceBuilder:

    def __init__(
        self,
        hold_time=1.0,
        release_time=0.4,
        max_length=500
    ):

        self.text = ""
        self.history = []
        self.undo_stack = []

        self.hold_time = hold_time
        self.release_time = release_time
        self.max_length = max_length

        self.current_sign = None
        self.sign_started = 0.0

        self.last_accepted = None
        self.release_started = None

    def save_undo(self):

        self.undo_stack.append(self.text)

        if len(self.undo_stack) > 100:
            self.undo_stack.pop(0)

    def add_sign(self, sign):

        sign = str(sign).strip().upper()

        if sign in ["", "UNKNOWN", "NOTHING"]:
            return False

        if sign == "SPACE":
            return self.add_space()

        if sign in ["DEL", "DELETE", "BACKSPACE"]:
            return self.backspace()

        if len(self.text) + len(sign) > self.max_length:
            return False

        self.save_undo()

        self.text += sign

        return True

    def update(self, prediction):

        now = time.monotonic()

        if not prediction.get("accepted", False):

            self.current_sign = None

            if prediction.get("status") == "No hands detected":

                if self.release_started is None:
                    self.release_started = now

                elif now - self.release_started >= self.release_time:
                    self.last_accepted = None

            else:
                self.release_started = None

            return False

        self.release_started = None

        sign = prediction.get("sign", "Unknown")

        if sign == "Unknown":
            return False

        if sign != self.current_sign:

            self.current_sign = sign
            self.sign_started = now

            return False

        if sign == self.last_accepted:
            return False

        elapsed = now - self.sign_started

        if elapsed >= self.hold_time:

            if self.add_sign(sign):

                self.last_accepted = sign

                return True

        return False

    def add_space(self):

        if (
            self.text
            and not self.text.endswith(" ")
            and len(self.text) < self.max_length
        ):

            self.save_undo()

            self.text += " "

            return True

        return False

    def backspace(self):

        if not self.text:
            return False

        self.save_undo()

        self.text = self.text[:-1]

        return True

    def undo(self):

        if not self.undo_stack:
            return False

        self.text = self.undo_stack.pop()

        return True

    def reset_tracking(self):

        self.current_sign = None
        self.last_accepted = None
        self.release_started = None
        self.sign_started = 0.0

    def clear(self):

        if self.text:
            self.save_undo()

        self.text = ""

        self.reset_tracking()

    def get_text(self):

        return self.text

    def save_sentence(self):

        sentence = self.text.strip()

        if not sentence:
            return None

        record = {

            "sentence": sentence,

            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),

            "characters": len(sentence),

            "words": len(sentence.split())

        }

        self.history.append(record)

        self.clear()

        return record

    def get_history(self):

        return self.history.copy()

    def get_status(self):

        return {

            "text": self.text,

            "characters": len(self.text),

            "words": len(self.text.split()),

            "saved_sentences": len(self.history),

            "current_sign": self.current_sign

        }


if __name__ == "__main__":

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("INTELLIGENT SENTENCE BUILDER")
    print("=" * 50)

    builder = SentenceBuilder()

    for letter in "HELLO":

        builder.add_sign(letter)

    builder.add_space()

    for letter in "WORLD":

        builder.add_sign(letter)

    print("Generated text:", builder.get_text())

    assert builder.get_text() == "HELLO WORLD"

    builder.backspace()

    print("After backspace:", builder.get_text())

    builder.undo()

    print("After undo:", builder.get_text())

    record = builder.save_sentence()

    print("Saved sentence:", record["sentence"])

    print("Sentence history:", builder.get_history())

    assert builder.get_text() == ""

    # Test automatic sign acceptance
    prediction = {
        "accepted": True,
        "sign": "A"
    }

    builder.update(prediction)

    time.sleep(1.1)

    assert builder.update(prediction)
    assert builder.get_text() == "A"

    # Holding the same sign must not repeat it
    assert not builder.update(prediction)

    print("Automatic acceptance test passed!")

    # Release hand to allow a repeated letter
    no_hand = {
        "accepted": False,
        "status": "No hands detected"
    }

    builder.update(no_hand)

    time.sleep(0.5)

    builder.update(no_hand)

    builder.update(prediction)

    time.sleep(1.1)

    builder.update(prediction)

    assert builder.get_text() == "AA"

    print("Repeated letter test passed!")

    print("\nAll sentence builder tests passed!")
    print("Sentence builder is ready!")
