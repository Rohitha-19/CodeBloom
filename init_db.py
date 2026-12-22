"""Initialize the local database and optionally create the sample demo account."""
import os
from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from app import app
from database import get_db, init_db


with app.app_context():
    init_db()
    db = get_db()
    if os.getenv("SEED_DEMO", "").lower() == "true":
        existing = db.execute("SELECT id FROM users WHERE email = ?", ("demo@codebloom.local",)).fetchone()
        if not existing:
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash, timezone, created_at) VALUES (?, ?, ?, ?, ?)",
                ("Alex", "demo@codebloom.local", generate_password_hash("bloom123"), "UTC", datetime.now(timezone.utc).isoformat()),
            )
            user_id = cursor.lastrowid
            today = datetime.now(timezone.utc).date()
            sample = [
                ("Two Sum", "https://leetcode.com/problems/two-sum/", "LeetCode", "Easy", "Arrays", 18, "Use a hash map to look up the complement.", "A one-pass map gives linear time.", 10),
                ("Valid Parentheses", "https://leetcode.com/problems/valid-parentheses/", "LeetCode", "Easy", "Stacks", 22, "Push opening brackets and match on close.", "Stacks model nested structure naturally.", 10),
                ("Merge Intervals", "https://leetcode.com/problems/merge-intervals/", "LeetCode", "Medium", "Sorting", 35, "Sort by start, then merge overlapping ranges.", "Sorting makes overlap detection straightforward.", 25),
            ]
            for index, row in enumerate(sample):
                db.execute(
                    "INSERT INTO problems (user_id, title, url, platform, difficulty, topic, time_minutes, approach, summary, solved_on, xp, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user_id, *row[:8], (today - timedelta(days=2-index)).isoformat(), row[8], datetime.now(timezone.utc).isoformat()),
                )
            db.execute("UPDATE users SET xp = 45 WHERE id = ?", (user_id,))
            db.commit()
    print("Database initialized.")
