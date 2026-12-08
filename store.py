"""Everything Mini Muse saves lives here, in one SQLite file."""
import re
import sqlite3
import threading
from datetime import datetime

TABLES = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, saved_at TEXT);
CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, due TEXT);
CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS deletion_log (memory_id INTEGER, deleted_at TEXT);
"""

SMALL_WORDS = set(
    "a an the and or but if is are was were be been am i me my mine you your he she his her it its we our "
    "they their this that these those of to in on at for from with by as do does did have has had can could "
    "will would should what when where which who why how about not no so just please tell".split()
)


def now():
    return datetime.now().isoformat(timespec="minutes")


def words(text):
    """The important words in a text. "My exams" becomes {"exam"}."""
    found = re.findall(r"\w+", text.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in found if w not in SMALL_WORDS}


class Store:
    def __init__(self, path="minimuse.db"):
        # FastAPI answers requests on several threads, so they share one connection and take turns.
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        self.db.execute("PRAGMA secure_delete = ON")
        self.db.executescript(TABLES)

    def run(self, sql, *values):
        with self.lock:
            return [dict(row) for row in self.db.execute(sql, values).fetchall()]

    def close(self):
        self.db.close()

    # name

    def name(self):
        rows = self.run("SELECT value FROM settings WHERE key = 'name'")
        return rows[0]["value"] if rows else ""

    def set_name(self, name):
        self.run("INSERT OR REPLACE INTO settings VALUES ('name', ?)", name)

    # memories

    def memories(self):
        return self.run("SELECT * FROM memories ORDER BY id DESC")

    def memory(self, memory_id):
        rows = self.run("SELECT * FROM memories WHERE id = ?", memory_id)
        return rows[0] if rows else None

    def remember(self, text):
        self.run("INSERT INTO memories (text, saved_at) VALUES (?, ?)", text, now())

    def correct(self, memory_id, text):
        self.run("UPDATE memories SET text = ?, saved_at = ? WHERE id = ?", text, now(), memory_id)

    def relevant(self, question, limit=8):
        asked = words(question)
        return sorted(self.memories(), key=lambda m: -len(asked & words(m["text"])))[:limit]

    def forget(self, memory_id):
        """Delete a memory and every copy of it in this file. Returns similar things still saved."""
        found = self.run("SELECT * FROM memories WHERE id = ?", memory_id)
        if not found:
            return None
        self.run("DELETE FROM memories WHERE id = ?", memory_id)
        self.clear_chat()
        self.run("INSERT INTO deletion_log VALUES (?, ?)", memory_id, now())
        self.run("VACUUM")
        return self.similar(found[0]["text"])

    def forget_row_only(self, memory_id):
        """What a basic assistant does. Only evals.py uses this, for the "before" column."""
        self.run("DELETE FROM memories WHERE id = ?", memory_id)

    def similar(self, text):
        target = words(text)
        left = [m["text"] for m in self.memories()] + ["Task: " + t["title"] for t in self.tasks()]
        return [x for x in left if target and len(target & words(x)) * 2 >= len(target)]

    def deletions(self):
        return self.run("SELECT * FROM deletion_log ORDER BY rowid DESC")

    # tasks

    def tasks(self):
        return self.run("SELECT * FROM tasks ORDER BY due = '', due, id")

    def task(self, task_id):
        rows = self.run("SELECT * FROM tasks WHERE id = ?", task_id)
        return rows[0] if rows else None

    def add_task(self, title, due=""):
        self.run("INSERT INTO tasks (title, due) VALUES (?, ?)", title, due)

    def delete_task(self, task_id):
        self.run("DELETE FROM tasks WHERE id = ?", task_id)

    # chat

    def messages(self, limit=6):
        return self.run("SELECT * FROM messages ORDER BY id DESC LIMIT ?", limit)[::-1]

    def save_message(self, role, text):
        self.run("INSERT INTO messages (role, text) VALUES (?, ?)", role, text)

    def clear_chat(self):
        self.run("DELETE FROM messages")
