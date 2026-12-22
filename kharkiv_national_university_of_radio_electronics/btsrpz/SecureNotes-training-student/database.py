from __future__ import annotations

import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS note_access (
    note_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    UNIQUE(note_id, user_id),
    FOREIGN KEY (note_id) REFERENCES notes(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS login_attempts (
    username TEXT PRIMARY KEY,
    failures INTEGER NOT NULL,
    window_start REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS csrf_contexts (
    context_hash TEXT PRIMARY KEY,
    csrf_token TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_time TEXT NOT NULL,
    level TEXT NOT NULL,
    subject_id INTEGER,
    claimed_username TEXT,
    operation TEXT NOT NULL,
    result TEXT NOT NULL,
    object_id INTEGER,
    error_code TEXT
);
"""


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = Path(current_app.instance_path) / current_app.config["DATABASE_NAME"]
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(_error: BaseException | None = None) -> None:
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


def hash_password(password: str) -> str:
    return generate_password_hash(
        password,
        method="scrypt:32768:8:3",
        salt_length=16,
    )


def seed_training_data() -> None:
    db = get_db()

    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        return

    with db:
        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            ("alice", hash_password("TrainingPass1!")),
        )

        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            ("bob", hash_password("TrainingPass2!")),
        )

        alice_id = db.execute(
            "SELECT id FROM users WHERE username = ?",
            ("alice",),
        ).fetchone()["id"]

        db.execute(
            "INSERT INTO notes (owner_id, title, content) VALUES (?, ?, ?)",
            (
                alice_id,
                "Приватна нотатка Alice",
                "Це приватний навчальний запис Alice.",
            ),
        )


def init_app(app) -> None:
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()
        seed_training_data()
