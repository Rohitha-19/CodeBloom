# CodeBloom

CodeBloom is a responsive, manual coding-practice tracker built with Flask, SQLite, and vanilla JavaScript. No coding platform APIs, scraping, or third-party account integrations are used.

## Features

- Password-hashed accounts and signed, HTTP-only sessions
- Manual problem logging for LeetCode, GeeksforGeeks, CodeChef, and other platforms
- Problem editing and confirmed deletion, with earned XP and historical badges preserved correctly
- Difficulty-based XP, progressive levels, daily streaks, and an animated plant
- Daily solve, older-problem revision, and learning-note quests with one-time local-day XP rewards
- A user-specific, timezone-aware 12-month coding activity calendar with daily counts and intensity levels
- Achievement badges, activity heatmap, filters, and searchable history
- Persisted badge unlocks, level-up celebrations, and dismissible XP rewards
- Daily reflection journal, weekly activity, and difficulty statistics
- Friendly comeback welcome after a break; progress and plant stage are never reset
- Per-user IANA timezone for local check-in dates

## Run locally

Python 3.9+ is recommended (the project uses `zoneinfo`).

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `SECRET_KEY` in `.env` to a long, random value before using the app beyond local development. Then start the server:

```powershell
python app.py
```

Visit <http://127.0.0.1:5000>. The SQLite database is initialized automatically on startup. To initialize it explicitly:

```powershell
python init_db.py
```

### Demo account

Set `SEED_DEMO=true` in `.env`, then run `python init_db.py`. Sign in with `demo@codebloom.local` / `bloom123`. Set the flag back to `false` afterward; the sample user is only for local exploration.

## Configuration

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session signing secret |
| `DATABASE_PATH` | SQLite file path (defaults to `codebloom.sqlite3` in the project directory) |
| `FLASK_DEBUG` | Enable the Flask development debugger (`false` by default) |
| `COOKIE_SECURE` | Set `true` when serving over HTTPS |
| `SEED_DEMO` | Opt-in demo user and sample problem data |

## API overview

JSON endpoints live under `/api`: `POST /register`, `POST /login`, `POST /logout`, `GET /me`, `GET /dashboard`, `GET|POST /problems`, `PUT|DELETE /problems/<id>`, `POST /quests/revise`, `GET|POST /journal`, and `GET /insights`. Authenticated endpoints require the session cookie. The browser sends manual, user-entered records only.

## Data and dates

Users, problems, journal entries, quest completions, and achievement unlocks have explicit SQLite relationships and foreign-key constraints. Journal entries are unique per user and local date and update in place; historical entries are preserved. Problem URLs are unique per user, case-insensitively. Check-in dates and daily quests use the timezone selected by the browser at registration; all timestamps are stored as UTC ISO strings. Streaks allow activity today or yesterday to continue a streak, and missed days do not remove XP or plant growth.

Problem edits retain the original check-in date, creation time, and XP award. Deleting a problem removes its recorded base XP and recalculates level, activity, and statistics; separately earned quest rewards and unlocked badges remain historical achievements.
