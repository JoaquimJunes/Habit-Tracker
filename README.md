# Habit Analytics (Linux)

A native, local-first, non-gamified analytical habit tracker for Linux built with **PyQt6** and **SQLite** (no browser or internet required).

## Features
- **Native Desktop Window:** Standalone PyQt6 application with custom `QPainter` vector charts and hover tooltips.
- **Binary & Quantitative Habits:** Track simple completions or numeric measurements (minutes, pages, km, etc.) with optional reference baselines.
- **No Gamification:** No streaks-as-punishment, XP, or badges—focused on **7d / 30d / 90d rolling consistency rates**, **linear trend slopes**, **day-of-week patterns**, **365-day calendar heatmaps**, and **cross-habit Pearson correlations**.
- **Full Management & Portability:** Edit, archive, restore, or delete habits; export/import backups in **CSV** or **JSON**; load a **90-day demo dataset** in one click (`Load Demo Data (90d)`).
- **Local SQLite Storage:** Data is stored in `~/.local/share/habit-analytics/habits.db`.

## Run
```bash
./run.sh
```

## Run Tests
```bash
cd backend && pytest -v
```
