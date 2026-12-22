import os
import sqlite3
from flask import g


def database_path():
    return os.getenv("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "codebloom.sqlite3"))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(database_path())
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'UTC',
            xp INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            url TEXT NOT NULL DEFAULT '',
            platform TEXT NOT NULL DEFAULT 'Other',
            difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
            topic TEXT NOT NULL,
            time_minutes INTEGER NOT NULL DEFAULT 0 CHECK (time_minutes >= 0),
            approach TEXT NOT NULL DEFAULT '',
            summary TEXT NOT NULL DEFAULT '',
            solved_on TEXT NOT NULL,
            xp INTEGER NOT NULL CHECK (xp >= 0),
            created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS unique_user_problem_url
            ON problems(user_id, lower(url)) WHERE url <> '';
        CREATE UNIQUE INDEX IF NOT EXISTS unique_user_problem_title_platform
            ON problems(user_id, lower(title), lower(platform));
        CREATE INDEX IF NOT EXISTS problems_user_solved ON problems(user_id, solved_on);
        CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            entry_date TEXT NOT NULL,
            reflection TEXT NOT NULL DEFAULT '',
            goal TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, entry_date)
        );
        CREATE TABLE IF NOT EXISTS quest_completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            quest_date TEXT NOT NULL,
            quest_key TEXT NOT NULL CHECK (quest_key IN ('solve', 'revise', 'document')),
            problem_id INTEGER REFERENCES problems(id) ON DELETE SET NULL,
            UNIQUE(user_id, quest_date, quest_key)
        );
        CREATE TABLE IF NOT EXISTS user_achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            achievement_key TEXT NOT NULL,
            unlocked_at TEXT NOT NULL,
            UNIQUE(user_id, achievement_key)
        );
        """
    )
    db.commit()
