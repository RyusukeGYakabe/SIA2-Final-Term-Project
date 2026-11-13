"""
database.py  --  Partner A: SQLite database, signup/login, favorites

Partner B can use it like this in the GUI:

    import database as db

    db.init_db()                                  # call once at app start
    ok, msg = db.signup("alice", "MyPass123")     # register form
    ok, msg, user_id = db.login("alice", "MyPass123")   # login form
    db.add_favorite(user_id, video_dict)          # bookmark button
"""

import sqlite3
from contextlib import contextmanager

import security

DB_NAME = "app.db"

MIN_USERNAME_LEN = 3
MIN_PASSWORD_LEN = 6


# ---------------------------------------------------------------------------
# Connection + setup
# ---------------------------------------------------------------------------
@contextmanager
def get_connection():
    """
    Open a connection (rows can be read like dicts). Use it with `with`:
    it commits on success, rolls back on error, and always closes the
    connection so Windows doesn't keep the file locked.
    """
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create the tables if they don't exist yet. Safe to call every launch."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt          TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS favorites (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL,
                video_id      TEXT NOT NULL,
                title         TEXT,
                channel       TEXT,
                thumbnail_url TEXT,
                added_at      TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user_id, video_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )


# ---------------------------------------------------------------------------
# Signup / Login
# ---------------------------------------------------------------------------
def signup(username, password):
    """Register a new user. Returns (success, message)."""
    username = username.strip()

    if len(username) < MIN_USERNAME_LEN:
        return False, f"Username must be at least {MIN_USERNAME_LEN} characters."
    if len(password) < MIN_PASSWORD_LEN:
        return False, f"Password must be at least {MIN_PASSWORD_LEN} characters."

    salt = security.new_salt()
    pw_hash = security.hash_password(password, salt)

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                (username, pw_hash, salt),
            )
    except sqlite3.IntegrityError:
        return False, "That username is already taken."

    return True, "Account created! You can now log in."


def login(username, password):
    """Check credentials. Returns (success, message, user_id or None)."""
    username = username.strip()

    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, password_hash, salt FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if row is None:
        # Hash anyway so timing doesn't reveal whether the username exists.
        security.hash_password(password, security.new_salt())
        return False, "Invalid username or password.", None

    if security.verify_password(password, row["salt"], row["password_hash"]):
        return True, "Login successful.", row["id"]

    return False, "Invalid username or password.", None


# ---------------------------------------------------------------------------
# Favorites (optional feature)
# ---------------------------------------------------------------------------
def add_favorite(user_id, video):
    """
    Bookmark a video. `video` is a dict with keys:
        video_id, title, channel, thumbnail_url
    Returns (success, message).
    """
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO favorites (user_id, video_id, title, channel, thumbnail_url)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    video["video_id"],
                    video.get("title"),
                    video.get("channel"),
                    video.get("thumbnail_url"),
                ),
            )
    except sqlite3.IntegrityError:
        return False, "Already in your favorites."
    return True, "Added to favorites."


def remove_favorite(user_id, video_id):
    """Remove a bookmark. Returns True if something was deleted."""
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM favorites WHERE user_id = ? AND video_id = ?",
            (user_id, video_id),
        )
    return cur.rowcount > 0


def get_favorites(user_id):
    """Return a list of dicts (newest first) for the user's bookmarked videos."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT video_id, title, channel, thumbnail_url, added_at
            FROM favorites
            WHERE user_id = ?
            ORDER BY added_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def is_favorite(user_id, video_id):
    """True if the user already bookmarked this video (for a star icon)."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND video_id = ?",
            (user_id, video_id),
        ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# Quick self-test:  python database.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import os

    DB_NAME = "test_app.db"
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)

    init_db()
    print(signup("alice", "secret123"))        # success
    print(signup("alice", "another1"))         # duplicate
    print(signup("ab", "secret123"))           # too short
    print(login("alice", "secret123"))         # success
    print(login("alice", "wrongpass"))         # fail
    print(login("nobody", "secret123"))        # fail

    _, _, uid = login("alice", "secret123")
    vid = {"video_id": "abc123", "title": "Tkinter Tutorial",
           "channel": "Code Channel", "thumbnail_url": "https://example.com/t.jpg"}
    print(add_favorite(uid, vid))
    print(add_favorite(uid, vid))              # duplicate
    print(is_favorite(uid, "abc123"))
    print(get_favorites(uid))
    print(remove_favorite(uid, "abc123"))
    print(get_favorites(uid))

    os.remove(DB_NAME)
    print("Self-test finished.")
