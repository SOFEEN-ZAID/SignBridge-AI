
import sqlite3

from pathlib import Path
from datetime import datetime
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "signbridge.db"


class Database:

    def __init__(self, db_path=DB_PATH):

        self.db_path = db_path

        self.initialize_database()

    @contextmanager
    def connect(self):

        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        try:

            yield connection

            connection.commit()

        except Exception:

            connection.rollback()

            raise

        finally:

            connection.close()

    def initialize_database(self):

        with self.connect() as conn:

            conn.executescript("""

                CREATE TABLE IF NOT EXISTS sentences (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language TEXT NOT NULL,
                    sentence TEXT NOT NULL,
                    characters INTEGER,
                    words INTEGER,
                    created_at TEXT NOT NULL

                );

                CREATE TABLE IF NOT EXISTS sessions (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language TEXT NOT NULL,
                    duration REAL DEFAULT 0,
                    recognized_signs INTEGER DEFAULT 0,
                    average_confidence REAL DEFAULT 0,
                    created_at TEXT NOT NULL

                );

                CREATE TABLE IF NOT EXISTS learning_progress (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language TEXT NOT NULL,
                    sign TEXT NOT NULL,
                    attempts INTEGER DEFAULT 0,
                    correct INTEGER DEFAULT 0,
                    updated_at TEXT NOT NULL,

                    UNIQUE(language, sign)

                );

                CREATE TABLE IF NOT EXISTS settings (

                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL

                );

            """)

    def timestamp(self):

        return datetime.now().isoformat(
            timespec="seconds"
        )

    def validate_language(self, language):

        language = language.upper()

        if language not in ["ASL", "ISL"]:

            raise ValueError("Invalid language")

        return language

    def save_sentence(self, language, sentence):

        language = self.validate_language(language)

        sentence = sentence.strip()

        if not sentence:
            return None

        with self.connect() as conn:

            cursor = conn.execute("""

                INSERT INTO sentences (
                    language,
                    sentence,
                    characters,
                    words,
                    created_at
                )

                VALUES (?, ?, ?, ?, ?)

            """, (

                language,
                sentence,
                len(sentence),
                len(sentence.split()),
                self.timestamp()

            ))

            return cursor.lastrowid

    def get_sentences(self, language=None, limit=100):

        limit = max(1, min(1000, int(limit)))

        with self.connect() as conn:

            if language:

                language = self.validate_language(language)

                rows = conn.execute("""

                    SELECT * FROM sentences
                    WHERE language = ?
                    ORDER BY id DESC
                    LIMIT ?

                """, (language, limit)).fetchall()

            else:

                rows = conn.execute("""

                    SELECT * FROM sentences
                    ORDER BY id DESC
                    LIMIT ?

                """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def delete_sentence(self, sentence_id):

        with self.connect() as conn:

            cursor = conn.execute(

                "DELETE FROM sentences WHERE id = ?",

                (sentence_id,)

            )

            return cursor.rowcount > 0

    def clear_history(self):

        with self.connect() as conn:

            conn.execute("DELETE FROM sentences")

    def save_session(
        self,
        language,
        duration,
        recognized_signs,
        average_confidence
    ):

        language = self.validate_language(language)

        duration = max(0, float(duration))

        recognized_signs = max(
            0, int(recognized_signs)
        )

        average_confidence = max(
            0, min(100, float(average_confidence))
        )

        with self.connect() as conn:

            cursor = conn.execute("""

                INSERT INTO sessions (
                    language,
                    duration,
                    recognized_signs,
                    average_confidence,
                    created_at
                )

                VALUES (?, ?, ?, ?, ?)

            """, (

                language,
                duration,
                recognized_signs,
                average_confidence,
                self.timestamp()

            ))

            return cursor.lastrowid

    def get_sessions(self, limit=100):

        limit = max(1, min(1000, int(limit)))

        with self.connect() as conn:

            rows = conn.execute("""

                SELECT * FROM sessions
                ORDER BY id DESC
                LIMIT ?

            """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def update_learning(
        self,
        language,
        sign,
        correct
    ):

        language = self.validate_language(language)

        sign = sign.strip().upper()

        if not sign:
            raise ValueError("Empty sign")

        correct = int(bool(correct))

        with self.connect() as conn:

            conn.execute("""

                INSERT INTO learning_progress (
                    language,
                    sign,
                    attempts,
                    correct,
                    updated_at
                )

                VALUES (?, ?, 1, ?, ?)

                ON CONFLICT(language, sign)

                DO UPDATE SET

                    attempts = attempts + 1,

                    correct = learning_progress.correct
                              + excluded.correct,

                    updated_at = excluded.updated_at

            """, (

                language,
                sign,
                correct,
                self.timestamp()

            ))

    def get_learning_progress(self, language):

        language = self.validate_language(language)

        with self.connect() as conn:

            rows = conn.execute("""

                SELECT * FROM learning_progress
                WHERE language = ?
                ORDER BY sign

            """, (language,)).fetchall()

            results = []

            for row in rows:

                item = dict(row)

                item["accuracy"] = round(

                    item["correct"]
                    / max(1, item["attempts"])
                    * 100,

                    2

                )

                results.append(item)

            return results

    def save_setting(self, key, value):

        with self.connect() as conn:

            conn.execute("""

                INSERT INTO settings (key, value)

                VALUES (?, ?)

                ON CONFLICT(key)

                DO UPDATE SET
                    value = excluded.value

            """, (key, str(value)))

    def get_setting(self, key, default=None):

        with self.connect() as conn:

            row = conn.execute("""

                SELECT value FROM settings
                WHERE key = ?

            """, (key,)).fetchone()

            return row["value"] if row else default

    def get_statistics(self):

        with self.connect() as conn:

            sentences = conn.execute("""

                SELECT
                    COUNT(*) AS total_sentences,
                    COALESCE(SUM(words), 0) AS total_words,
                    COALESCE(SUM(characters), 0)
                    AS total_characters

                FROM sentences

            """).fetchone()

            sessions = conn.execute("""

                SELECT
                    COUNT(*) AS total_sessions,
                    COALESCE(SUM(duration), 0)
                    AS total_duration,
                    COALESCE(SUM(recognized_signs), 0)
                    AS total_signs,

                    COALESCE(
                        SUM(average_confidence
                            * recognized_signs)
                        / NULLIF(SUM(recognized_signs), 0),
                        0
                    ) AS average_confidence

                FROM sessions

            """).fetchone()

            learning = conn.execute("""

                SELECT
                    COALESCE(SUM(attempts), 0)
                    AS learning_attempts,

                    COALESCE(SUM(correct), 0)
                    AS correct_attempts

                FROM learning_progress

            """).fetchone()

            result = {

                **dict(sentences),
                **dict(sessions),
                **dict(learning)

            }

            result["average_confidence"] = round(
                result["average_confidence"], 2
            )

            result["learning_accuracy"] = round(

                result["correct_attempts"]
                / max(1, result["learning_attempts"])
                * 100,

                2

            )

            return result


if __name__ == "__main__":

    from tempfile import TemporaryDirectory

    print("=" * 50)
    print("SIGNBRIDGE AI PRO")
    print("SQLITE DATABASE ENGINE")
    print("=" * 50)

    # Initialize the real application database
    database = Database()

    print("Database created:", DB_PATH)

    # Use a temporary database for testing
    with TemporaryDirectory() as folder:

        db = Database(
            Path(folder) / "test.db"
        )

        sentence_id = db.save_sentence(
            "ASL", "HELLO WORLD"
        )

        db.save_sentence(
            "ISL", "GOOD MORNING"
        )

        assert len(db.get_sentences()) == 2

        print("Sentence storage: PASSED")

        db.save_session(
            "ASL", 120, 25, 94.5
        )

        assert len(db.get_sessions()) == 1

        print("Session storage: PASSED")

        db.update_learning("ASL", "A", True)
        db.update_learning("ASL", "A", True)
        db.update_learning("ASL", "A", False)

        progress = db.get_learning_progress("ASL")

        assert progress[0]["attempts"] == 3

        assert progress[0]["correct"] == 2

        print("Learning progress: PASSED")

        db.save_setting("language", "ASL")

        assert db.get_setting("language") == "ASL"

        print("Settings storage: PASSED")

        print("\nDashboard statistics:")

        for key, value in db.get_statistics().items():

            print(f"{key}: {value}")

        assert db.delete_sentence(sentence_id)

        assert len(db.get_sentences()) == 1

        print("\nHistory deletion: PASSED")

        db.clear_history()

        assert len(db.get_sentences()) == 0

        print("Clear history: PASSED")

    print("\nAll database tests passed!")

    print("Database engine is ready!")
