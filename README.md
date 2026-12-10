# Habit Analytics (Linux)

A native, local-first analytical habit tracker, session timer, and screen-time monitor for Linux built with **PyQt6** and **SQLite** (no browser or internet required).

## Features
- **Native Desktop Window & Tray Icon:** Standalone PyQt6 application with custom `QPainter` vector charts, hover tooltips, background mode, system tray icon, and Dark/Light theme toggle.
- **Binary & Quantitative Habits:** Track simple completions or numeric measurements (minutes, pages, km, etc.) with optional reference baselines, daily/weekly goals, and comma-separated tags.
- **Analytics & Streaks:** 7d / 30d / 90d rolling consistency rates, linear trend slopes, mandatory-day-aware current/longest streaks, day-of-week patterns, 365-day calendar heatmaps with journal notes, and cross-habit Pearson correlations.
- **Weekly Review & Screen-Time History:** Week-over-week adherence comparison plus a 7-day screen-time history chart and break reminders.
- **Session Timer:** Stopwatch and Countdown/Pomodoro modes with `{name} [{tag}]` tracking, desktop completion notifications, and optional auto-logging to linked quantitative habits.
- **Productivity & Portability:** Drag-and-drop habit reordering, quick-log keyboard shortcuts (`Alt+1..9`, `Alt+T`, `Alt+N`), one-step undo, PNG/PDF chart export, CSV/JSON import & export, and a 90-day demo dataset.
- **Local SQLite Storage:** Data is stored in `~/.local/share/habit-analytics/habits.db`.

## Run
```bash
./run.sh
```

A desktop launcher is also installed at `~/.local/share/applications/habit-analytics.desktop`.

## Run Tests
```bash
PYTHONPATH=. pytest backend/tests -v
```
