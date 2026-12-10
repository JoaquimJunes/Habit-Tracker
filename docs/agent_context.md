# AI‑Agent Context Documentation

This document provides a concise overview of the **Habit‑Analytics** project so contributors and AI agents can quickly understand the architecture, layout, and how to extend or maintain the system.

---

## Repository Layout
```text
habit-analytics/
├─ backend/                # FastAPI backend and shared domain/DB layer
│   ├─ pyproject.toml
│   ├─ app/
│   │   ├─ __init__.py
│   │   ├─ main.py               # FastAPI entry point
│   │   ├─ analytics.py          # Core analytics & streak logic
│   │   ├─ db.py                 # SQLite schema, migrations & connection helper
│   │   ├─ models.py             # Pydantic schemas
│   │   ├─ notifications.py      # Notification evaluation & notify-send helper
│   │   └─ seed.py               # 90-day demo dataset loader
│   └─ tests/                    # Pytest suite
│       ├─ test_analytics.py
│       ├─ test_api.py
│       ├─ test_goals.py
│       ├─ test_notifications.py
│       ├─ test_p2.py
│       └─ test_timer.py
├─ desktop/                # Native PyQt6 desktop application
│   ├─ __init__.py
│   ├─ app.py               # Main Qt application (8 pages, tray, shortcuts, themes)
│   ├─ charts.py            # Custom QPainter charts (TimeSeries, Weekday, Heatmap, Sparkline)
│   ├─ store.py             # Direct SQLite persistence helpers (re-uses backend models/analytics)
│   ├─ autostart.py         # XDG autostart (.config/autostart/habit-analytics.desktop)
│   ├─ screentime.py        # Active screen-time tracker & break-reminder evaluator
│   └─ icons/
│       └─ tray.png         # System tray icon
├─ frontend/                # Legacy web UI prototype assets
│   ├─ index.html
│   ├─ app.js
│   ├─ charts.js
│   └─ styles.css
├─ docs/                    # Architecture & planning docs
│   ├─ agent_context.md
│   ├─ next_features_plan.md
│   └─ SessionTimer.md
├─ run.sh                   # Convenience launcher: `python3 desktop/app.py`
└─ README.md                # Project overview
```

---

## Backend (`backend/app/`)
* **Database (`db.py`):** Uses standard-library `sqlite3` (`~/.local/share/habit-analytics/habits.db` by default, overrideable via `HABIT_DB_PATH`). Tables: `habits`, `habit_entries`, `notification_settings`, `screen_time_daily`, `timer_sessions`.
* **Schemas (`models.py`):** Pydantic models for habits (including `daily_goal`, `weekly_goal_days`, `tags`, `display_order`), entries, analytics outputs, `NotificationSettings` (including `theme`, `run_in_background`, `start_on_boot`, `break_reminder_*`), and `TimerSessionCreate`/`TimerSessionOut`.
* **Analytics (`analytics.py`):** Pure-Python calculations for 7d/30d/90d rolling consistency rates, linear trend slopes, mandatory-day-aware streaks (`compute_streak`), `goal_hit_rate`, day-of-week patterns, calendar heatmaps (with entry notes), and pairwise Pearson correlations.
* **Notifications (`notifications.py`):** `evaluate_notifications()` detects missing daily logs and inactivity/downward-trend warnings; `send_desktop_notification()` dispatches OS alerts via `notify-send`.
* **REST API (`main.py`):** Optional FastAPI server exposing CRUD, analytics, correlations, demo seeding, CSV/JSON export/import, and `/api/timer-sessions`.

---

## Desktop Application (`desktop/`)
* **Main UI (`app.py`):** PyQt6 `QMainWindow` with a persistent system tray icon, dark/light theme toggle (`DARK_QSS` / `LIGHT_QSS`), tag filtering, drag-and-drop habit reordering, quick-log keyboard shortcuts (`Alt+1..9`, `Alt+T`, `Alt+N`), one-step undo, PNG/PDF chart export, and 8 stacked pages:
  1. Daily Log (with multi-line `NoteDialog`)
  2. Overview (with streaks & sparklines)
  3. Habit Detail (stats, time-series, weekday chart, 365-day heatmap)
  4. Correlations
  5. Notifications & Behavior settings
  6. Data & Archive (CSV/JSON export & JSON import)
  7. Weekly Review (Habits delta table + 7-day Screen Time chart)
  8. Session Timer (Stopwatch & Countdown/Pomodoro with optional auto-logging to quantitative habits)
* **Charts (`charts.py`):** Custom `QPainter` vector widgets (`TimeSeriesWidget`, `WeekdayChartWidget`, `HeatmapWidget`, `SparklineWidget`) with hover tooltips and `set_chart_theme()` for dark/light palette switching.
* **Data Access (`store.py`):** `HabitStore` queries SQLite directly and calls `backend/app/analytics.py` without requiring a running HTTP server.
* **Autostart & Screen Time (`autostart.py`, `screentime.py`):** `autostart.py` manages `~/.config/autostart/habit-analytics.desktop`; `screentime.py` tracks daily active seconds and break-reminder intervals.
* **Launcher:** `./run.sh` runs `desktop/app.py`, and `~/.local/share/applications/habit-analytics.desktop` provides a desktop menu shortcut.

---

## Build / Test Commands
```bash
cd /home/pedro/code/habit-analytics

# Run the desktop app
./run.sh

# Run the backend API server (optional)
cd backend && uvicorn app.main:app --reload

# Run the full test suite (17 tests)
PYTHONPATH=. pytest backend/tests -v
```
