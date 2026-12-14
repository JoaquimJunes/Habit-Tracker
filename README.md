# Habit Tracker (Habit Analytics)

A native, local-first analytical habit tracker, session timer, and screen-time monitor for Linux built with **PyQt6** and **SQLite** (no browser or internet required).

**Project Website:** https://joaquimjunes.github.io/Habit-Tracker/

## Features
- **Native Desktop Window & Tray Icon:** Standalone PyQt6 application with custom `QPainter` vector charts, hover tooltips, background mode, system tray icon, and Dark/Light theme toggle.
- **Binary & Quantitative Habits:** Track simple completions or numeric measurements (minutes, pages, km, etc.) with optional reference baselines, daily/weekly goals, mandatory days, and comma-separated tags.
- **Analytics & Streaks:** 7d / 30d / 90d rolling consistency rates, linear trend slopes, mandatory-day-aware current/longest streaks, day-of-week patterns, 365-day calendar heatmaps with journal notes, and cross-habit Pearson correlations.
- **Weekly Review & Screen-Time History:** Week-over-week adherence comparison plus a 7-day screen-time history chart and break reminders.
- **Session Timer:** Stopwatch and Countdown/Pomodoro modes with `{name} [{tag}]` tracking, desktop completion notifications, and optional auto-logging to linked quantitative habits.
- **Productivity & Portability:** Drag-and-drop habit reordering, quick-log keyboard shortcuts (`Alt+1..9`, `Alt+T`, `Alt+N`), one-step undo, PNG/PDF chart export, CSV/JSON import & export, and a 90-day demo dataset.
- **Local SQLite Storage:** Data is stored locally in `~/.local/share/habit-analytics/habits.db`.

## Requirements
- **Python** >= 3.11
- **Desktop app:** `PyQt6`, `pydantic`
- **Optional backend API & tests:** `fastapi`, `uvicorn`, `pytest`

## Quick Start
```bash
git clone git@github.com:JoaquimJunes/Habit-Tracker.git
cd Habit-Tracker
pip install PyQt6 pydantic fastapi uvicorn
./run.sh
```

If a desktop launcher is installed, it lives at `~/.local/share/applications/habit-analytics.desktop`.

## Project Structure
```text
├── desktop/    # PyQt6 desktop UI, QPainter charts, tray, screen-time & SQLite store
├── backend/    # Core models, analytics engine, SQLite schema, FastAPI app & tests
├── frontend/   # Static web UI assets
├── docs/       # Architecture notes and feature plans
├── site/       # GitHub Pages project website
└── run.sh      # Desktop application launcher
```

## Running Tests
```bash
PYTHONPATH=.:backend pytest backend/tests -v
```
