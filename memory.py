"""Long-term memory in a small SQLite database."""
import sqlite3
from contextlib import contextmanager

from .config import data_dir


@contextmanager
def db():
    conn = sqlite3.connect(data_dir() / "assistant.db")
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, role TEXT, content TEXT);
            CREATE TABLE IF NOT EXISTS notes(text TEXT UNIQUE);
            CREATE TABLE IF NOT EXISTS tasks(text TEXT UNIQUE, done INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS chunks(source TEXT, text TEXT, embedding TEXT);
        """)
        with conn:  # commits on success
            yield conn
    finally:
        conn.close()


def add_message(role: str, content: str) -> None:
    with db() as c:
        c.execute("INSERT INTO messages(role, content) VALUES (?, ?)", (role, content))


def history(limit: int = 10) -> list[dict]:
    with db() as c:
        rows = c.execute(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [{"role": r, "content": t} for r, t in reversed(rows)]


def clear_chat() -> None:
    with db() as c:
        c.execute("DELETE FROM messages")


def save_note(text: str) -> None:
    with db() as c:
        c.execute("INSERT OR IGNORE INTO notes(text) VALUES (?)", (text,))


def all_notes() -> list[str]:
    with db() as c:
        return [row[0] for row in c.execute("SELECT text FROM notes")]


def add_task(text: str) -> None:
    with db() as c:
        c.execute("INSERT OR REPLACE INTO tasks(text, done) VALUES (?, 0)", (text,))


def open_tasks() -> list[str]:
    with db() as c:
        return [row[0] for row in c.execute("SELECT text FROM tasks WHERE done = 0")]


def finish_task(text: str) -> bool:
    with db() as c:
        return c.execute("UPDATE tasks SET done = 1 WHERE text = ?", (text,)).rowcount > 0
