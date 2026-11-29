# Habit Analytics (Linux)

A local-first, non-gamified analytical habit tracker for Linux.

## Features
- **Binary & Quantitative Habits:** Track simple completions or numeric measurements (minutes, pages, km, etc.) with optional reference baselines.
- **No Gamification:** No streaks-as-punishment, XP, or badges—focused on **7d / 30d / 90d rolling consistency rates**, **linear trend slopes**, **day-of-week patterns**, and **365-day calendar heatmaps**.
- **Local SQLite Storage:** Data is stored in `~/.local/share/habit-analytics/habits.db` with one-click **CSV / JSON export**.

## Run
```bash
./run.sh
```

## Run Tests
```bash
cd backend && pytest -v
```
