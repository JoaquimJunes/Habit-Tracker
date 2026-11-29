# AI‑Agent Context Documentation

This document provides a concise yet comprehensive overview of the **Habit‑Analytics** project so that downstream AI agents (or new human contributors) can quickly understand the architecture, design decisions, and how to extend or maintain the system.

---

## Repository Layout
```
habit-analytics/
├─ backend/                # FastAPI backend and data layer
│   └─ app/
│       ├─ __init__.py
│       ├─ main.py               # FastAPI entry point
│       ├─ analytics.py          # Core analytics logic
│       ├─ db.py                 # SQLite DB helper (SQLModel)
│       ├─ models.py             # Pydantic/SQLModel schemas
│       ├─ notifications.py       # Notification evaluation & templates
│       └─ seed.py                # Sample data loader
│   └─ tests/                    # Pytest suite for backend
│       ├─ test_api.py
│       ├─ test_analytics.py
│       └─ test_notifications.py
├─ desktop/                # Native PyQt6 desktop application
│   ├─ __init__.py
│   ├─ app.py               # Main Qt application
│   ├─ charts.py            # Chart widgets (matplotlib integration)
│   ├─ store.py             # Persistence helpers (re‑uses backend models)
│   ├─ autostart.py         # Placeholder for system‑d autostart integration
│   └─ screentime.py        # Placeholder for screen‑time tracking
├─ frontend/                # (Optional) web UI prototype assets
│   ├─ index.html
│   ├─ app.js
│   ├─ charts.js
│   └─ styles.css
├─ docs/                    # Documentation (this file lives here)
├─ run.sh                   # Convenience script: `python3 desktop/app.py`
└─ README.md                # Project overview
```

---

## Backend (FastAPI)
* **Entry point:** `backend/app/main.py` starts the FastAPI server on **localhost:8765** (default). The server exposes a small REST API used by the desktop client for CRUD operations on habit data.
* **Data model:** Defined in `backend/app/models.py` using **SQLModel** (built on top of SQLite). Key tables include:
  - `Habit`
  - `HabitEntry`
  - `NotificationSettings`
  - **Placeholder columns** for future features (`run_as_background`, `startup_enabled`, `screen_time_limit`).
* **Analytics:** `backend/app/analytics.py` contains pure‑Python functions that calculate streaks, trends, and missing‑day detection. These functions are also imported directly by the desktop app, avoiding an extra HTTP round‑trip for internal calls.
* **Notifications:** `backend/app/notifications.py` implements `evaluate_notifications(settings, data)` which returns a list of `NotificationItem` objects. The desktop UI renders them as dismissible banners and also fires a system notification via `notify‑send` as a fallback.
* **Testing:** All backend logic is covered by pytest (`backend/tests/`). Running `pytest -q` passes **8/8** tests.

---

## Desktop Application (PyQt6)
* **Main UI:** `desktop/app.py` builds a Qt `QMainWindow` with a sidebar for habit selection, a central chart area (`charts.py`), and a status bar for notifications.
* **Data Access:** The UI imports the same backend modules (`backend/app/*.py`) so it can call analytics functions directly and share the SQLite connection via `backend/app/db.py`. This eliminates the need for a separate web‑server in production.
* **Notification UI:** `desktop/app.py` listens to the list returned by `evaluate_notifications` and displays them using `QMessageBox`‑style banners. Users can disable global or per‑habit notifications via the settings dialog (saved in the `NotificationSettings` table).
* **Autostart & Screen‑time (placeholders):**
  - `desktop/autostart.py` sketches a **systemd user unit** (`~/.config/systemd/user/habit-analytics.service`) that would launch the app on login. The file is currently a stub – the UI will later expose a toggle.
  - `desktop/screentime.py` provides a simple `QTimer`‑based skeleton to measure active‑window time and emit a break reminder after a configurable limit.
* **Running the app:** `./run.sh` executes `python3 desktop/app.py`. The script also sets `QT_QPA_PLATFORM=wayland` when available, falling back to X11.

---

## Build / Run Instructions
```bash
# Clone (already present) and enter repo
cd /home/pedro/code/habit-analytics

# Install dependencies (use a virtualenv if desired)
python -m venv .venv
source .venv/bin/activate
pip install -r backend/pyproject.toml  # contains fastapi, sqlmodel, pytest, etc.
pip install -r desktop/requirements.txt  # PyQt6, matplotlib

# Run the desktop app (development mode)
./run.sh

# Run the backend alone (for API testing)
cd backend && uvicorn app.main:app --reload

# Execute the test suite
pytest -q
```

---

## Future Extension Points
| Feature | Current State | Where to Implement |
|---------|----------------|--------------------|
| **Background daemon mode** | Placeholder column `run_as_background` in `models.py` | Add a systemd **user service** that starts the backend without UI; expose CLI flag `--daemon`.
| **Boot‑time autostart** | `desktop/autostart.py` stub | Populate the unit file, enable/disable via `systemctl --user enable habit-analytics.service`.
| **Screen‑time break reminders** | `desktop/screentime.py` skeleton | Hook into Qt’s focus‑changed events, store `screen_time_limit` in settings, trigger `notify‑send`.
| **Custom notification templates** | Configurable in `notifications.py` | Extend UI settings dialog to edit Jinja‑style templates stored in DB.

---

## How AI Agents Should Use This Repo
1. **Read this file** to understand the high‑level architecture.
2. **Follow the directory map** when locating code to modify (backend vs. desktop).
3. **Commit any new work** after updating the documentation to keep history consistent.
4. **Use the placeholder modules** (`autostart.py`, `screentime.py`) as entry points for the next set of features.
5. **Run tests** after changes to guarantee existing functionality is preserved.

---

*Generated automatically for AI‑agent consumption.*
