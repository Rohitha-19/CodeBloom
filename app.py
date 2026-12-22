import os
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import close_db, get_db, init_db

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-this-secret"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(days=14),
)

XP_BY_DIFFICULTY = {"Easy": 10, "Medium": 25, "Hard": 40}
ACHIEVEMENTS = [
    ("first-bloom", "First Step", "Your first coding problem is complete!", "🌱", "Logged your first coding problem."),
    ("five-strong", "Five & Thriving", "Five problems solved with care.", "🌼", "Solved five coding problems."),
    ("tenacity", "Tenacity", "Tenacity turns practice into progress.", "🌿", "Solved ten coding problems."),
    ("week-of-growth", "Week of Growth", "A full week of showing up.", "🔥", "Reached a seven-day coding streak."),
    ("well-rounded", "Well-Rounded", "A curious mind grows in every direction.", "🪴", "Practiced three different topics."),
]


def json_error(message, status=400):
    return jsonify({"error": message}), status


def authenticated(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return json_error("Please sign in to continue.", 401)
        return fn(*args, **kwargs)
    return wrapped


def user_timezone(user):
    try:
        return ZoneInfo(user["timezone"] or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def local_today(user):
    return datetime.now(timezone.utc).astimezone(user_timezone(user)).date()


def get_user(db):
    if not session.get("user_id"):
        return None
    return db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()


def current_streak(dates, today):
    days = set(dates)
    cursor = today if today in days else today - timedelta(days=1)
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def longest_streak(dates):
    ordered = sorted(date.fromisoformat(day) for day in dates)
    longest = run = 0
    previous = None
    for day in ordered:
        run = run + 1 if previous and day == previous + timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    return longest


def level_for_xp(xp):
    level = 1
    threshold = 100
    remaining = xp
    while remaining >= threshold:
        remaining -= threshold
        level += 1
        threshold = 100 + (level - 1) * 25
    return {"level": level, "in_level": remaining, "next_level_xp": threshold}


def eligible_achievement_keys(total_problems, total_topics, best_streak):
    unlocked = set()
    if total_problems >= 1:
        unlocked.add("first-bloom")
    if total_problems >= 5:
        unlocked.add("five-strong")
    if total_problems >= 10:
        unlocked.add("tenacity")
    if best_streak >= 7:
        unlocked.add("week-of-growth")
    if total_topics >= 3:
        unlocked.add("well-rounded")
    return unlocked


def persist_new_achievements(db, user_id, total_problems, total_topics):
    dates = [
        row["solved_on"]
        for row in db.execute(
            "SELECT DISTINCT solved_on FROM problems WHERE user_id = ?", (user_id,)
        ).fetchall()
    ]
    eligible = eligible_achievement_keys(
        total_problems, total_topics, longest_streak(dates)
    )
    newly_unlocked = []
    now = datetime.now(timezone.utc).isoformat()
    for key, title, description, icon, reason in ACHIEVEMENTS:
        if key not in eligible:
            continue
        cursor = db.execute(
            "INSERT OR IGNORE INTO user_achievements (user_id, achievement_key, unlocked_at) "
            "VALUES (?, ?, ?)",
            (user_id, key, now),
        )
        if cursor.rowcount:
            newly_unlocked.append({
                "key": key,
                "title": title,
                "description": description,
                "icon": icon,
                "image_url": f"/static/badges/{key}.svg",
                "unlock_reason": reason,
            })
    return newly_unlocked


def level_transition(previous_xp, current_xp):
    old_level = level_for_xp(previous_xp)["level"]
    new_level = level_for_xp(current_xp)["level"]
    if new_level <= old_level:
        return None
    return {"previous_level": old_level, "new_level": new_level}


def daily_quests(db, user, today):
    day = today.isoformat()
    solved = db.execute(
        "SELECT COUNT(*) AS n FROM problems WHERE user_id = ? AND solved_on = ?",
        (user["id"], day),
    ).fetchone()["n"]
    revised = db.execute(
        "SELECT 1 FROM quest_completions qc "
        "JOIN problems p ON p.id = qc.problem_id AND p.user_id = qc.user_id "
        "WHERE qc.user_id = ? AND qc.quest_date = ? AND qc.quest_key = 'revise' AND p.solved_on < ?",
        (user["id"], day, day),
    ).fetchone()
    revise_reward = db.execute(
        "SELECT 1 FROM quest_completions WHERE user_id = ? AND quest_date = ? AND quest_key = 'revise'",
        (user["id"], day),
    ).fetchone()
    documented = db.execute(
        "SELECT COUNT(*) AS n FROM problems WHERE user_id = ? AND solved_on = ? AND length(trim(summary)) >= 20",
        (user["id"], day),
    ).fetchone()["n"]
    journal_documented = db.execute(
        "SELECT 1 FROM journal_entries WHERE user_id = ? AND entry_date = ? AND length(trim(reflection)) >= 20",
        (user["id"], day),
    ).fetchone()
    documented_done = db.execute(
        "SELECT 1 FROM quest_completions WHERE user_id = ? AND quest_date = ? AND quest_key = 'document'",
        (user["id"], day),
    ).fetchone()
    solve_reward = db.execute(
        "SELECT 1 FROM quest_completions WHERE user_id = ? AND quest_date = ? AND quest_key = 'solve'",
        (user["id"], day),
    ).fetchone()
    return [
        {"key": "solve", "title": "Solve a problem", "detail": "One thoughtful solution", "done": solved > 0, "xp": 15, "reward_claimed": solve_reward is not None},
        {"key": "revise", "title": "Revisit an old friend", "detail": "Mark a saved problem from an earlier day as revised", "done": revised is not None, "xp": 10, "reward_claimed": revise_reward is not None},
        {"key": "document", "title": "Capture a lesson", "detail": "Save a 20+ character takeaway in a problem note or journal", "done": documented > 0 or journal_documented is not None, "xp": 10, "reward_claimed": documented_done is not None},
    ]


def activity_calendar(db, user, today):
    period_start = today - timedelta(days=364)
    rows = db.execute(
        "SELECT solved_on, COUNT(*) AS count FROM problems "
        "WHERE user_id = ? AND solved_on BETWEEN ? AND ? GROUP BY solved_on",
        (user["id"], period_start.isoformat(), today.isoformat()),
    ).fetchall()
    activity = {row["solved_on"]: row["count"] for row in rows}

    grid_start = period_start - timedelta(days=(period_start.weekday() + 1) % 7)
    grid_end = today + timedelta(days=(5 - today.weekday()) % 7)
    weeks = []
    cursor = grid_start
    while cursor <= grid_end:
        week = []
        for _ in range(7):
            in_period = period_start <= cursor <= today
            day = cursor.isoformat() if in_period else None
            week.append({"date": day, "count": activity.get(day, 0) if day else 0})
            cursor += timedelta(days=1)
        weeks.append(week)

    month_labels = {}
    month = period_start.replace(day=1)
    if month < period_start:
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    while month <= today:
        week_index = (month - grid_start).days // 7
        month_labels.setdefault(week_index, []).append(month.strftime("%b"))
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)

    return {
        "weeks": weeks,
        "months": [
            {"week_index": index, "label": " / ".join(labels)}
            for index, labels in sorted(month_labels.items())
        ],
        "total_problems": sum(activity.values()),
        "period_days": 365,
    }


def dashboard_data(db, user):
    today = local_today(user)
    rows = db.execute(
        "SELECT solved_on, COUNT(*) AS count FROM problems WHERE user_id = ? GROUP BY solved_on",
        (user["id"],),
    ).fetchall()
    activity = {r["solved_on"]: r["count"] for r in rows}
    streak = current_streak(activity.keys(), today)
    best_streak = longest_streak(activity.keys())
    stats = db.execute(
        "SELECT COUNT(*) AS total, COALESCE(SUM(time_minutes), 0) AS minutes, "
        "COUNT(DISTINCT topic) AS topics FROM problems WHERE user_id = ?",
        (user["id"],),
    ).fetchone()
    recent = db.execute(
        "SELECT id, title, platform, difficulty, topic, solved_on, xp FROM problems "
        "WHERE user_id = ? ORDER BY solved_on DESC, created_at DESC LIMIT 5",
        (user["id"],),
    ).fetchall()
    revisable = db.execute(
        "SELECT id, title, solved_on FROM problems WHERE user_id = ? AND solved_on < ? "
        "ORDER BY solved_on DESC, created_at DESC LIMIT 5",
        (user["id"], today.isoformat()),
    ).fetchall()
    topics = db.execute(
        "SELECT topic, COUNT(*) AS count FROM problems WHERE user_id = ? "
        "GROUP BY topic ORDER BY count DESC LIMIT 5",
        (user["id"],),
    ).fetchall()
    persisted_badges = db.execute(
        "SELECT achievement_key FROM user_achievements WHERE user_id = ?",
        (user["id"],),
    ).fetchall()
    unlocked_keys = eligible_achievement_keys(stats["total"], stats["topics"], best_streak)
    unlocked_keys.update(row["achievement_key"] for row in persisted_badges)
    achievements = [
        {
            "key": key,
            "title": title,
            "description": description,
            "icon": icon,
            "image_url": f"/static/badges/{key}.svg",
            "unlock_reason": reason,
            "unlocked": key in unlocked_keys,
        }
        for key, title, description, icon, reason in ACHIEVEMENTS
    ]
    level = level_for_xp(user["xp"])
    return {
        "user": {"name": user["name"], "timezone": user["timezone"], "xp": user["xp"], **level},
        "today": today.isoformat(),
        "streak": streak,
        "comeback": bool(activity and today - date.fromisoformat(max(activity)) > timedelta(days=1)),
        "stats": {"problems": stats["total"], "minutes": stats["minutes"], "topics": stats["topics"]},
        "quests": daily_quests(db, user, today),
        "recent": [dict(row) for row in recent],
        "revisable": [dict(row) for row in revisable],
        "topics": [dict(row) for row in topics],
        "achievements": achievements,
        "heatmap": activity_calendar(db, user, today),
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/me")
def me():
    db = get_db()
    user = get_user(db)
    if user is None:
        return jsonify({"authenticated": False})
    return jsonify({"authenticated": True, **dashboard_data(db, user)})


@app.post("/api/register")
def register():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    tz = str(payload.get("timezone", "UTC"))
    if not name or len(name) > 60:
        return json_error("Add a name of up to 60 characters.")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return json_error("Enter a valid email address.")
    if len(password) < 8 or len(password) > 256:
        return json_error("Use a password between 8 and 256 characters.")
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        return json_error("Choose a valid timezone.")
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash, timezone, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, email, generate_password_hash(password), tz, datetime.now(timezone.utc).isoformat()),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        db.rollback()
        if "UNIQUE constraint failed" in str(exc):
            return json_error("That email already has an account.", 409)
        raise
    session.clear()
    session["user_id"] = cursor.lastrowid
    session.permanent = True
    return jsonify({"ok": True, **dashboard_data(db, get_user(db))}), 201


@app.post("/api/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    if len(password) > 256:
        return json_error("Email or password didn't match.", 401)
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        return json_error("Email or password didn't match.", 401)
    session.clear()
    session["user_id"] = user["id"]
    session.permanent = True
    return jsonify({"ok": True, **dashboard_data(db, user)})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/dashboard")
@authenticated
def dashboard():
    db = get_db()
    return jsonify(dashboard_data(db, get_user(db)))


def validate_problem_payload(payload):
    if not isinstance(payload, dict):
        return None, "Provide problem details as a JSON object."
    title = str(payload.get("title") or "").strip()
    url = str(payload.get("url") or "").strip()
    platform = str(payload.get("platform") or "Other").strip()
    difficulty = str(payload.get("difficulty") or "").strip()
    topic = str(payload.get("topic") or "").strip()
    summary = str(payload.get("summary") or "").strip()
    approach = str(payload.get("approach") or "").strip()
    raw_minutes = payload.get("time_minutes", 0)
    try:
        minutes = int(raw_minutes)
    except (ValueError, TypeError):
        return None, "Time taken must be a whole number of minutes."
    if isinstance(raw_minutes, bool) or (isinstance(raw_minutes, float) and not raw_minutes.is_integer()):
        return None, "Time taken must be a whole number of minutes."
    if not title or len(title) > 160:
        return None, "Add a problem title (up to 160 characters)."
    if difficulty not in XP_BY_DIFFICULTY:
        return None, "Choose Easy, Medium, or Hard."
    if not topic or len(topic) > 80:
        return None, "Add a topic (up to 80 characters)."
    if not platform or len(platform) > 50:
        return None, "Add a platform (up to 50 characters)."
    if minutes < 0 or minutes > 1440:
        return None, "Time taken must be between 0 and 1440 minutes."
    if len(summary) > 2000 or len(approach) > 2000:
        return None, "Approach and learning summary must each be under 2000 characters."
    if url:
        if len(url) > 2048:
            return None, "Problem links must be 2048 characters or fewer."
        try:
            parsed_url = urlsplit(url)
            valid_url = parsed_url.scheme in ("http", "https") and bool(parsed_url.hostname)
        except ValueError:
            valid_url = False
        if not valid_url:
            return None, "Enter a valid http:// or https:// problem link."
    return {
        "title": title,
        "url": url,
        "platform": platform,
        "difficulty": difficulty,
        "topic": topic,
        "time_minutes": minutes,
        "summary": summary,
        "approach": approach,
    }, None


@app.route("/api/problems", methods=["GET", "POST"])
@authenticated
def problems():
    db = get_db()
    user = get_user(db)
    if request.method == "GET":
        search = request.args.get("q", "").strip()
        difficulty = request.args.get("difficulty", "").strip()
        topic = request.args.get("topic", "").strip()
        query = "SELECT * FROM problems WHERE user_id = ?"
        args = [user["id"]]
        if search:
            query += " AND (title LIKE ? OR topic LIKE ? OR platform LIKE ?)"
            args.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        if difficulty in XP_BY_DIFFICULTY:
            query += " AND difficulty = ?"
            args.append(difficulty)
        if topic:
            query += " AND topic = ?"
            args.append(topic)
        query += " ORDER BY solved_on DESC, created_at DESC"
        return jsonify({"problems": [dict(r) for r in db.execute(query, args).fetchall()]})

    payload, validation_error = validate_problem_payload(request.get_json(silent=True))
    if validation_error:
        return json_error(validation_error)
    title = payload["title"]
    url = payload["url"]
    platform = payload["platform"]
    difficulty = payload["difficulty"]
    topic = payload["topic"]
    summary = payload["summary"]
    approach = payload["approach"]
    minutes = payload["time_minutes"]
    # A URL is optional; when present it is unique per account, including normalized case.
    if url and db.execute(
        "SELECT 1 FROM problems WHERE user_id = ? AND lower(url) = lower(?)", (user["id"], url)
    ).fetchone():
        return json_error("You've already logged this problem link.", 409)
    if db.execute(
        "SELECT 1 FROM problems WHERE user_id = ? AND lower(title) = lower(?) AND lower(platform) = lower(?)",
        (user["id"], title, platform),
    ).fetchone():
        return json_error("You've already logged a problem with this title on that platform.", 409)
    today = local_today(user).isoformat()
    xp = XP_BY_DIFFICULTY[difficulty]
    previous_xp = user["xp"]
    try:
        cursor = db.execute(
            "INSERT INTO problems (user_id, title, url, platform, difficulty, topic, time_minutes, approach, summary, solved_on, xp, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, url, platform, difficulty, topic, minutes, approach, summary, today, xp, datetime.now(timezone.utc).isoformat()),
        )
    except sqlite3.IntegrityError:
        db.rollback()
        return json_error("You've already logged this problem on that platform.", 409)
    db.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (xp, user["id"]))
    bonus = 0
    quests_completed = []
    solve_quest = db.execute(
        "INSERT OR IGNORE INTO quest_completions (user_id, quest_date, quest_key) VALUES (?, ?, 'solve')",
        (user["id"], today),
    )
    if solve_quest.rowcount:
        bonus += 15
        quests_completed.append("solve")
    if len(summary) >= 20:
        document_quest = db.execute(
            "INSERT OR IGNORE INTO quest_completions (user_id, quest_date, quest_key) VALUES (?, ?, 'document')",
            (user["id"], today),
        )
    else:
        document_quest = None
    if document_quest and document_quest.rowcount:
        bonus += 10
        quests_completed.append("document")
    if bonus:
        db.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (bonus, user["id"]))
    totals = db.execute(
        "SELECT COUNT(*) AS problems, COUNT(DISTINCT topic) AS topics "
        "FROM problems WHERE user_id = ?",
        (user["id"],),
    ).fetchone()
    newly_unlocked = persist_new_achievements(
        db, user["id"], totals["problems"], totals["topics"]
    )
    total_xp_earned = xp + bonus
    level_up = level_transition(previous_xp, previous_xp + total_xp_earned)
    db.commit()
    return jsonify({
        "ok": True,
        "problem_id": cursor.lastrowid,
        "title": title,
        "difficulty": difficulty,
        "xp_earned": xp,
        "bonus_xp": bonus,
        "total_xp_earned": total_xp_earned,
        "quests_completed": quests_completed,
        "level_up": level_up,
        "newly_unlocked_badges": newly_unlocked,
        "dashboard": dashboard_data(db, get_user(db)),
    }), 201


@app.put("/api/problems/<int:problem_id>")
@authenticated
def update_problem(problem_id):
    db = get_db()
    user = get_user(db)
    problem = db.execute(
        "SELECT * FROM problems WHERE id = ? AND user_id = ?",
        (problem_id, user["id"]),
    ).fetchone()
    if problem is None:
        return json_error("That problem wasn't found in your garden.", 404)

    payload, validation_error = validate_problem_payload(request.get_json(silent=True))
    if validation_error:
        return json_error(validation_error)
    duplicate_url = db.execute(
        "SELECT 1 FROM problems WHERE user_id = ? AND id <> ? AND url <> '' AND lower(url) = lower(?)",
        (user["id"], problem_id, payload["url"]),
    ).fetchone() if payload["url"] else None
    if duplicate_url:
        return json_error("You've already logged this problem link.", 409)
    duplicate_problem = db.execute(
        "SELECT 1 FROM problems WHERE user_id = ? AND id <> ? AND lower(title) = lower(?) AND lower(platform) = lower(?)",
        (user["id"], problem_id, payload["title"], payload["platform"]),
    ).fetchone()
    if duplicate_problem:
        return json_error("You've already logged a problem with this title on that platform.", 409)

    try:
        db.execute("BEGIN IMMEDIATE")
        problem = db.execute(
            "SELECT * FROM problems WHERE id = ? AND user_id = ?",
            (problem_id, user["id"]),
        ).fetchone()
        if problem is None:
            db.rollback()
            return json_error("That problem wasn't found in your garden.", 404)
        if payload["topic"] != problem["topic"]:
            totals = db.execute(
                "SELECT COUNT(*) AS problems, COUNT(DISTINCT topic) AS topics "
                "FROM problems WHERE user_id = ?",
                (user["id"],),
            ).fetchone()
            persist_new_achievements(db, user["id"], totals["problems"], totals["topics"])
        db.execute(
            "UPDATE problems SET title = ?, url = ?, platform = ?, difficulty = ?, topic = ?, "
            "time_minutes = ?, approach = ?, summary = ? WHERE id = ? AND user_id = ?",
            (
                payload["title"], payload["url"], payload["platform"], payload["difficulty"],
                payload["topic"], payload["time_minutes"], payload["approach"], payload["summary"],
                problem_id, user["id"],
            ),
        )
        updated = db.execute(
            "SELECT * FROM problems WHERE id = ? AND user_id = ?",
            (problem_id, user["id"]),
        ).fetchone()
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return json_error("These problem details conflict with another saved problem.", 409)
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Could not update problem %s for user %s", problem_id, user["id"])
        return json_error("That problem could not be updated. Please try again.", 500)
    return jsonify({
        "ok": True,
        "problem": dict(updated),
        "dashboard": dashboard_data(db, get_user(db)),
    })


@app.delete("/api/problems/<int:problem_id>")
@authenticated
def delete_problem(problem_id):
    db = get_db()
    user = get_user(db)
    try:
        db.execute("BEGIN IMMEDIATE")
        problem = db.execute(
            "SELECT * FROM problems WHERE id = ? AND user_id = ?",
            (problem_id, user["id"]),
        ).fetchone()
        if problem is None:
            db.rollback()
            return json_error("That problem wasn't found in your garden.", 404)
        current_xp = db.execute(
            "SELECT xp FROM users WHERE id = ?",
            (user["id"],),
        ).fetchone()["xp"]
        totals = db.execute(
            "SELECT COUNT(*) AS problems, COUNT(DISTINCT topic) AS topics "
            "FROM problems WHERE user_id = ?",
            (user["id"],),
        ).fetchone()
        persist_new_achievements(db, user["id"], totals["problems"], totals["topics"])
        new_xp = max(0, current_xp - problem["xp"])
        db.execute("DELETE FROM problems WHERE id = ? AND user_id = ?", (problem_id, user["id"]))
        db.execute("UPDATE users SET xp = ? WHERE id = ?", (new_xp, user["id"]))
        db.commit()
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Could not delete problem %s for user %s", problem_id, user["id"])
        return json_error("That problem could not be removed. Please try again.", 500)
    return jsonify({
        "ok": True,
        "problem_id": problem_id,
        "xp_removed": problem["xp"],
        "dashboard": dashboard_data(db, get_user(db)),
    })


@app.post("/api/quests/revise")
@authenticated
def revise_quest():
    db = get_db()
    user = get_user(db)
    today = local_today(user).isoformat()
    already = db.execute(
        "SELECT 1 FROM quest_completions qc "
        "JOIN problems p ON p.id = qc.problem_id AND p.user_id = qc.user_id "
        "WHERE qc.user_id = ? AND qc.quest_date = ? AND qc.quest_key = 'revise' AND p.solved_on < ?",
        (user["id"], today, today),
    ).fetchone()
    if already:
        return json_error("Today's revision quest is already complete.", 409)
    payload = request.get_json(silent=True) or {}
    try:
        problem_id = int(payload.get("problem_id"))
    except (ValueError, TypeError):
        return json_error("Choose a problem to revisit.")
    problem = db.execute(
        "SELECT solved_on FROM problems WHERE id = ? AND user_id = ?",
        (problem_id, user["id"]),
    ).fetchone()
    if problem is None:
        return json_error("That problem wasn't found in your history.", 404)
    if problem["solved_on"] >= today:
        return json_error("Choose a problem you solved before today.", 400)
    previous_xp = user["xp"]
    completion = db.execute(
        "INSERT OR IGNORE INTO quest_completions (user_id, quest_date, quest_key, problem_id) VALUES (?, ?, 'revise', ?)",
        (user["id"], today, problem_id),
    )
    reward = 10 if completion.rowcount else 0
    if not completion.rowcount:
        existing_valid = db.execute(
            "SELECT 1 FROM quest_completions qc "
            "JOIN problems p ON p.id = qc.problem_id AND p.user_id = qc.user_id "
            "WHERE qc.user_id = ? AND qc.quest_date = ? AND qc.quest_key = 'revise' AND p.solved_on < ?",
            (user["id"], today, today),
        ).fetchone()
        if existing_valid:
            return json_error("Today's revision quest is already complete.", 409)
        db.execute(
            "UPDATE quest_completions SET problem_id = ? "
            "WHERE user_id = ? AND quest_date = ? AND quest_key = 'revise'",
            (problem_id, user["id"], today),
        )
    if reward:
        db.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (reward, user["id"]))
    level_up = level_transition(previous_xp, previous_xp + reward)
    db.commit()
    return jsonify({
        "ok": True,
        "xp_earned": reward,
        "bonus_xp": 0,
        "quests_completed": ["revise"],
        "level_up": level_up,
        "dashboard": dashboard_data(db, get_user(db)),
    })


@app.route("/api/journal", methods=["GET", "POST"])
@authenticated
def journal():
    db = get_db()
    user = get_user(db)
    today = local_today(user).isoformat()
    if request.method == "GET":
        try:
            rows = db.execute(
                "SELECT * FROM journal_entries WHERE user_id = ? ORDER BY entry_date DESC LIMIT 30",
                (user["id"],),
            ).fetchall()
        except sqlite3.Error:
            app.logger.exception("Could not load journal entries for user %s", user["id"])
            return json_error("Your journal could not be loaded. Please try again.", 500)
        return jsonify({"entries": [dict(r) for r in rows], "today": today})
    payload = request.get_json(silent=True) or {}
    reflection = str(payload.get("reflection", "")).strip()
    goal = str(payload.get("goal", "")).strip()
    if not reflection:
        return json_error("Add a reflection about what went well today.")
    if not goal:
        return json_error("Add one thing you'd like to work on tomorrow.")
    if len(reflection) > 3000 or len(goal) > 500:
        return json_error("Reflection is limited to 3000 characters and goal to 500.")
    previous_xp = user["xp"]
    try:
        db.execute(
            "INSERT INTO journal_entries (user_id, entry_date, reflection, goal, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, entry_date) DO UPDATE SET reflection = excluded.reflection, goal = excluded.goal, updated_at = excluded.updated_at",
            (user["id"], today, reflection, goal, datetime.now(timezone.utc).isoformat()),
        )
        entry = db.execute(
            "SELECT * FROM journal_entries WHERE user_id = ? AND entry_date = ?",
            (user["id"], today),
        ).fetchone()
        quests_completed = []
        quest_xp = 0
        if len(reflection) >= 20:
            completion = db.execute(
                "INSERT OR IGNORE INTO quest_completions (user_id, quest_date, quest_key) VALUES (?, ?, 'document')",
                (user["id"], today),
            )
            if completion.rowcount:
                quests_completed.append("document")
                quest_xp = 10
                db.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (quest_xp, user["id"]))
        db.commit()
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Could not save journal entry for user %s", user["id"])
        return json_error("Your reflection could not be saved. Please try again.", 500)
    total_xp = previous_xp + quest_xp
    return jsonify({
        "ok": True,
        "entry": dict(entry),
        "xp_earned": quest_xp,
        "bonus_xp": quest_xp,
        "total_xp_earned": quest_xp,
        "quests_completed": quests_completed,
        "level_up": level_transition(previous_xp, total_xp),
        "dashboard": dashboard_data(db, get_user(db)),
    })


@app.get("/api/insights")
@authenticated
def insights():
    db = get_db()
    user = get_user(db)
    counts = db.execute(
        "SELECT difficulty, COUNT(*) AS count FROM problems WHERE user_id = ? GROUP BY difficulty",
        (user["id"],),
    ).fetchall()
    weekly = db.execute(
        "SELECT solved_on, COUNT(*) AS count FROM problems WHERE user_id = ? AND solved_on >= ? "
        "GROUP BY solved_on ORDER BY solved_on",
        (user["id"], (local_today(user) - timedelta(days=6)).isoformat()),
    ).fetchall()
    totals = db.execute(
        "SELECT COUNT(*) AS problems, COALESCE(SUM(time_minutes), 0) AS minutes, "
        "COUNT(DISTINCT topic) AS topics FROM problems WHERE user_id = ?",
        (user["id"],),
    ).fetchone()
    return jsonify({"difficulty": [dict(r) for r in counts], "weekly": [dict(r) for r in weekly], "totals": dict(totals)})


app.teardown_appcontext(close_db)
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
