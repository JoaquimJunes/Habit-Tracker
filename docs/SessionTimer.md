# Implementation Plan: Session Timer (`{name}{tag}`)

## Goal Description
Add a **Session Timer** feature to **Habit Analytics** so users can track the duration of `{name}{tag}` work/activity sessions directly in the PyQt6 desktop app. The timer will support both **Stopwatch** (count-up) and **Countdown / Pomodoro** modes, persist completed sessions to a new `timer_sessions` SQLite table, display session history and daily totals, and optionally log the tracked minutes to a linked quantitative habit.

---

## Proposed Changes

### 1. Database Schema & Pydantic Models
#### [MODIFY] [db.py](file:///home/pedro/code/habit-analytics/backend/app/db.py)
Add the `timer_sessions` table to `SCHEMA_SQL` with an index on `started_at`:
```sql
CREATE TABLE IF NOT EXISTS timer_sessions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tag TEXT,
    habit_id TEXT REFERENCES habits(id) ON DELETE SET NULL,
    mode TEXT NOT NULL CHECK (mode IN ('stopwatch', 'countdown')),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0),
    target_seconds INTEGER,
    started_at TEXT NOT NULL,
    ended_at TEXT NOT NULL,
    note TEXT
);

CREATE INDEX IF NOT EXISTS idx_timer_sessions_started
ON timer_sessions (started_at DESC);
```

#### [MODIFY] [models.py](file:///home/pedro/code/habit-analytics/backend/app/models.py)
Add `TimerMode`, `TimerSessionCreate`, and `TimerSessionOut` schemas:
```python
TimerMode = Literal["stopwatch", "countdown"]


class TimerSessionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    tag: Optional[str] = Field(default=None, max_length=60)
    habit_id: Optional[str] = None
    mode: TimerMode = "stopwatch"
    duration_seconds: int = Field(ge=1)
    target_seconds: Optional[int] = Field(default=None, ge=1)
    started_at: str
    ended_at: str
    note: Optional[str] = Field(default=None, max_length=500)


class TimerSessionOut(BaseModel):
    id: str
    name: str
    tag: Optional[str]
    habit_id: Optional[str]
    mode: TimerMode
    duration_seconds: int
    target_seconds: Optional[int]
    started_at: str
    ended_at: str
    note: Optional[str]
```

---

### 2. Persistence & Backend API
#### [MODIFY] [store.py](file:///home/pedro/code/habit-analytics/desktop/store.py)
Add `HabitStore` methods:
- `create_timer_session(payload: TimerSessionCreate, log_to_habit: bool = True) -> TimerSessionOut`
  - Inserts the row into `timer_sessions`.
  - If `log_to_habit` is `True` and `payload.habit_id` is set, looks up the habit; if it is `quantitative`, adds `round(payload.duration_seconds / 60.0, 2)` to today's `habit_entries` row (incrementing any existing value for today).
- `list_timer_sessions(limit: int = 100, tag: str | None = None) -> list[TimerSessionOut]`
- `delete_timer_session(session_id: str) -> None`
- `list_timer_tags() -> list[str]` (distinct non-empty tags for autocomplete).

#### [MODIFY] [main.py](file:///home/pedro/code/habit-analytics/backend/app/main.py)
Expose matching REST endpoints (`/timer-sessions` `GET`, `POST`, `DELETE`) for API parity.

---

### 3. Desktop UI (`Timer` Tab)
#### [MODIFY] [app.py](file:///home/pedro/code/habit-analytics/desktop/app.py)
1. **Sidebar Navigation**: Add a `"Timer"` button to the sidebar navigation list and register `_build_timer_page()` in `self.stack`.
2. **Timer Controls Card**:
   - **Session Name** (`QLineEdit`, required, e.g. `"Deep Work"`) + **Tag** (`QComboBox` editable, populated with existing tags, e.g. `"coding"`, `"study"`).
   - **Link to Habit** (`QComboBox` with `"None"` + active habits; checkbox `"Log minutes to linked quantitative habit"`).
   - **Mode Selector**: `Stopwatch` vs `Countdown / Pomodoro` (with quick preset buttons `25m`, `50m`, `5m` and a custom minutes `QSpinBox`).
   - **Clock Display**: Large monospace readout (`00:00:00`) updated every second via `QTimer` using `time.monotonic()` deltas for drift-free accuracy.
   - **Action Buttons**: `Start` / `Pause`, `Reset`, `Finish & Save`.
   - **Countdown Completion**: Triggers `send_desktop_notification("Timer Complete", f"{name} [{tag}] finished!")` when countdown reaches `00:00:00`.
3. **Summary & History**:
   - Summary cards showing **Today's Total**, **Sessions Today**, and **7-Day Total**.
   - `QTableWidget` listing recent sessions (`Date`, `Session {name}{tag}`, `Mode`, `Duration`, `Linked Habit`, `Delete`).

---

## Verification Plan

### Automated Tests
Create `backend/tests/test_timer.py` and run:
```bash
cd /home/pedro/code/habit-analytics/backend && pytest -v
```
Tests will verify:
1. Creating, listing, filtering by tag, and deleting `timer_sessions`.
2. Auto-logging elapsed minutes to a linked quantitative habit (and incrementing an existing entry for the same day).

### Manual Verification
1. Launch the desktop app via `./run.sh`.
2. Open the **Timer** tab, enter a session name and tag, run a Stopwatch session for a few seconds, pause/resume, and click **Finish & Save**.
3. Verify the session appears in the history table and persists across app restarts.
4. Test **Countdown** mode (e.g., 1 minute) and verify the desktop notification fires on completion.
