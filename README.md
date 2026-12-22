# 🌱 CodeBloom – Grow Your Coding Consistency

**A gamified coding practice tracker that turns daily problem-solving into a rewarding habit.**

CodeBloom is a full-stack web application designed to help students build consistent coding habits by manually tracking their programming practice across platforms like LeetCode, GeeksforGeeks, and CodeChef.

Instead of simply recording solved problems, CodeBloom makes the learning journey engaging through experience points (XP), progressive levels, daily coding quests, achievement badges, an interactive virtual plant, and a supportive comeback experience.

The application focuses on one simple idea:

**Consistency is not about coding perfectly every day. It's about growing a little every time you return.**

---

## ✨ Why CodeBloom?

Many students solve coding problems but struggle to maintain consistency. They may practise regularly for a few days, take a break, and find it difficult to get back into the habit.

Traditional problem trackers record progress, but they don't always make the learning journey motivating.

CodeBloom addresses this by combining manual coding activity tracking with gamification and positive reinforcement.

Every problem solved contributes to XP, every completed quest creates a small achievement, and every consistent coding day helps a virtual plant grow.

Even after a break, students can return without losing their accumulated progress.

---

## 🚀 Key Features

### 1. 🔐 User Authentication
- Individual user registration and login.
- Secure password hashing.
- User-specific data isolation.

### 2. 📝 Manual Coding Problem Tracker
Track coding problems solved across multiple platforms without external APIs or automatic scraping.

Supported platforms include:
- LeetCode
- GeeksforGeeks
- CodeChef
- HackerRank
- Other platforms

Each problem record includes:
- Problem title and URL.
- Coding platform.
- Difficulty level.
- Topic or category.
- Time taken.
- Problem-solving approach.
- Learning summary.

Additional capabilities:
- Edit existing problem records.
- Delete problems with confirmation.
- Search by title, topic, or platform.
- Filter by difficulty.
- Prevent duplicate problem URLs for the same user.

### 3. ⭐ XP and Level Progression

Turn coding practice into a rewarding experience.

| Problem Difficulty | XP Reward |
|---|---:|
| Easy | 10 XP |
| Medium | 25 XP |
| Hard | 40 XP |

- Earn XP for successfully logging problems.
- Earn bonus XP through daily quests.
- Progress through levels.
- View current level and progress bar.
- Receive encouraging XP notifications.
- Celebrate level-up achievements.

### 4. 🔥 Daily Streak Tracking
- Automatically calculate coding streaks using manually recorded activity.
- Count multiple problems on the same date as one active day.
- Track current and longest streaks.
- Handle local calendar dates using the user's configured timezone.
- Preserve historical activity.

### 5. 🌿 Interactive Virtual Plant

A virtual plant represents the user's coding journey.

As coding progress increases, the plant gradually grows through different stages:

- Seed
- Sprout
- Baby Plant
- Growing Plant
- Flowering Plant
- Blooming Tree

Plant growth is persistent and linked to accumulated progress.

Missing a coding day does not destroy previously achieved plant growth.

### 6. 🎯 Daily Coding Quests

Three daily quests encourage different aspects of learning.

| Quest | Completion condition | Bonus XP |
|---|---|---:|
| Solve a problem | Log at least one new problem today | Configured quest reward |
| Revisit an old friend | Revise a previously saved problem | +10 XP |
| Capture a lesson | Save a 20+ character learning takeaway | +10 XP |

Quest functionality:
- Daily completion tracking.
- Persistent quest records.
- Duplicate reward prevention.
- Immediate dashboard updates.
- Completion notification pop-up.

The learning quest can be completed through a problem learning summary or a daily journal reflection.

### 7. 🏆 Achievement Badge System
- Unlock badges based on predefined achievement conditions.
- Track achievement progress.
- Persist unlocked badges.
- Display badge notifications with images.
- Prevent duplicate badge unlocks.

Achievements provide additional encouragement as users reach coding milestones.

### 8. 📅 GitHub-Style Coding Activity Heatmap

Visualize coding consistency through a 12-month activity calendar.

Features:
- Daily problem-solving counts.
- Multiple activity intensity levels.
- Green contribution-style visualization.
- Date and problem-count tooltips.
- Month and weekday labels.
- Total activity overview.
- User-specific activity records.

### 9. 📖 Daily Coding Journal

A dedicated space for reflecting on the learning journey.

Users can record:
- What went well or what they learned today.
- What they want to improve tomorrow.

Additional features:
- Daily journal entries.
- Tomorrow's goal.
- Recent notes.
- Persistent journal history.
- Journal-based learning quest integration.

### 10. 💚 Comeback Mode

A supportive feature designed for students who temporarily lose their coding routine.

Instead of punishing missed days, CodeBloom welcomes users back with encouraging messages and a small comeback challenge.

Features:
- Detect a return after missed coding days.
- Display a personalized welcome-back experience.
- Offer a small coding challenge.
- Celebrate successful returns.
- Preserve previously earned XP.
- Preserve plant growth.
- Preserve unlocked achievements and historical records.

**No guilt. No punishment. Just another opportunity to grow.**

### 11. 📊 Growth and Statistics Dashboard
- Total problems solved.
- Total coding time invested.
- Topics explored.
- Weekly activity.
- Difficulty-wise statistics.
- Coding activity history.
- Current level and XP progress.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| HTML5 | Application structure |
| CSS3 | Styling, responsive layouts and animations |
| Vanilla JavaScript | Frontend interactions and API communication |
| Python | Backend programming |
| Flask | Web framework and REST API development |
| SQLite | Relational database |
| SQL | Database queries and data management |
| Werkzeug | Secure password hashing and verification |

**Architecture:** Frontend and backend are separated, communicating through Flask REST API endpoints using JSON.

---

## 🏗️ System Architecture

CodeBloom follows a simple three-layer architecture.

```mermaid
flowchart TB
    U["User"]
    subgraph Frontend["Presentation Layer"]
        UI["HTML5 + CSS3"]
        JS["Vanilla JavaScript"]
        UI --> JS
    end

    subgraph Backend["Application Layer"]
        API["Flask REST APIs"]
        AUTH["Authentication & Sessions"]
        LOGIC["Business Logic"]
        QUEST["XP, Levels, Streaks & Quests"]
        COMEBACK["Comeback & Achievements"]
        API --> AUTH
        API --> LOGIC
        LOGIC --> QUEST
        LOGIC --> COMEBACK
    end

    subgraph Database["Data Layer"]
        DB[("SQLite Database")]
        USERS["Users"]
        PROBLEMS["Problems & Revisions"]
        JOURNAL["Journal Entries"]
        REWARDS["Quest & Achievement Records"]
        DB --- USERS
        DB --- PROBLEMS
        DB --- JOURNAL
        DB --- REWARDS
    end

    U --> UI
    JS <-->|"HTTP / JSON"| API
    AUTH <--> DB
    LOGIC <--> DB
    QUEST <--> DB
    COMEBACK <--> DB
```

### Application Workflow

1. A user registers or logs into CodeBloom.
2. The frontend communicates with the Flask backend through REST APIs.
3. The user manually enters coding activity.
4. Flask validates the submitted data.
5. Valid records are stored in SQLite.
6. Business logic calculates XP, levels, streaks and quest progress.
7. Updated information is returned to the frontend.
8. The dashboard displays the user's latest coding progress and achievements.

---

## 🗄️ Database Design

CodeBloom uses SQLite to maintain persistent user-specific application data.

### Main Database Entities

| Entity | Responsibility |
|---|---|
| Users | Account details and timezone configuration |
| Problems | Manually recorded coding problems |
| Journal Entries | Daily reflections and tomorrow's goals |
| Revisions | Historical problem revision records |
| Quest Completions | Daily quest completion and reward tracking |
| Achievement Unlocks | Persisted badge achievements |

---

## 🔌 API Overview

All application JSON endpoints are organized under `/api`.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/register` | Register a new user |
| POST | `/api/login` | Authenticate a user |
| POST | `/api/logout` | End the session |
| GET | `/api/me` | Retrieve authenticated user information |
| GET | `/api/dashboard` | Retrieve dashboard information |
| GET | `/api/problems` | Retrieve coding problem records |
| POST | `/api/problems` | Create a problem record |
| PUT | `/api/problems/<id>` | Update a problem |
| DELETE | `/api/problems/<id>` | Delete a problem |
| POST | `/api/quests/revise` | Record an older problem revision |
| GET | `/api/journal` | Retrieve journal entries |
| POST | `/api/journal` | Create or update a daily journal entry |
| GET | `/api/insights` | Retrieve coding statistics and insights |

All problem records are entered manually by the user.

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.9 or later.
- pip.
- Git.
- A modern web browser.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/CodeBloom.git
cd CodeBloom
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

Open your browser:

**http://127.0.0.1:5000**

Create an account and start growing your coding garden!

---

## 📸 Screenshots

| Dashboard |
| :---: |
| ![CodeBloom Dashboard](Project-Image/Dashboard.png) |

| Overview |
| :---: |
| ![CodeBloom Overview](Project-Image/Overview.png) |

| Daily Journal |
| :---: |
| ![CodeBloom Daily Journal](Project-Image/Daily-Journal.png) |

| Your Growth |
| :---: |
| ![CodeBloom Your Growth](Project-Image/Your-Growth.png) |

---

## 🎯 Project Objectives

CodeBloom was developed to:

- Encourage consistent coding practice among students.
- Make problem-solving progress measurable.
- Build a habit of revisiting previously solved problems.
- Encourage students to document what they learn.
- Make coding practice more engaging through gamification.
- Provide a positive experience when returning after breaks.

---

## 🔮 Future Scope

Potential enhancements include:

- Exportable coding progress reports.
- Downloadable achievement certificates.
- Customizable virtual garden themes.
- Weekly and monthly coding goals.
- Optional calendar reminders.
- More achievement categories.
- Data export and backup functionality.

---

## 👩‍💻 Developer

**Developed as a personal full-stack development project.**

CodeBloom was inspired by a real challenge: maintaining consistency while practising coding problems.

The goal was to build something useful for students while strengthening practical knowledge of frontend development, backend APIs, database management, authentication, application architecture and full-stack integration.

---

## 💚 Final Thought

*"You don't have to bloom every day. Just keep your roots in."*

Every problem solved is progress. Every lesson learned is growth. Every comeback is another beginning.

**Happy Coding. Keep Growing! 🌱**
