# Habit-Analytics — Next Feature Plan

## Goal
Grow Habit-Analytics from a solid MVP into a polished, daily-driver desktop app. The plan is split into three priority tiers: **P0 Quality-of-Life** (must-have polish), **P1 New Features** (meaningful additions), and **P2 Enhancements** (nice-to-have).

---

## User Review Required

> [!IMPORTANT]
> Please review the priority ranking below before approving. If any feature should be re-prioritised, dropped, or added, let me know **before** I begin coding. Some features have design choices that need your sign-off (marked with ⚠️).

> [!WARNING]
> The **Goals / Targets** feature requires a schema migration (new DB column). It is backward-compatible (column is nullable), but the first run after the update will auto-migrate.

---

## Open Questions — ✅ Resolved

| # | Question | Decision |
|---|----------|----------|
| 1 | Tray icon visibility | **Always visible** (not conditional on background mode) |
| 2 | Streak reset rule | **Only on user-chosen mandatory days** (`target_days_per_week`; non-mandatory days don't break the streak) |
| 3 | Tags vs Categories | **Tags replace category** — `category` column is dropped from the UI; a new comma-separated `tags` column takes over |
| 4 | Weekly Review placement | **Standalone nav item** (new page, index 6) |
| 5 | Theme toggle | **In-app toggle** (button/menu in the main window) |

---

## Proposed Changes

---

### P0 — Quality of Life (High Priority)

#### 1. System Tray Icon + Show/Hide
Currently, background mode hides the window but gives no way to bring it back without a launcher. A system-tray icon fixes this.

**Files changed:**

##### [MODIFY] `desktop/app.py`
```python
# Add QSystemTrayIcon
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu

# In MainWindow.__init__:
self._tray = QSystemTrayIcon(self)
self._tray.setToolTip("Habit Analytics")
tray_menu = QMenu()
tray_menu.addAction("Show", self.show)
tray_menu.addAction("Quit", QApplication.instance().quit)
self._tray.setContextMenu(tray_menu)
self._tray.activated.connect(lambda r: self.show() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
self._tray.show()
```

A small PNG icon (32×32) will be added at `desktop/icons/tray.png`.

##### [NEW] `desktop/icons/tray.png`
Minimal green-circle SVG rendered to PNG at 32×32 px (generated programmatically via QPainter, no external asset needed).

---

#### 2. Streak Counter
Show a **current streak** and **longest streak** on both the Overview table and the Habit Detail page.

**Files changed:**

##### [MODIFY] `backend/app/analytics.py`
Add `compute_streak(entry_map, as_of, target_days_per_week)` returning `(current_streak, longest_streak)`:
```python
def compute_streak(entry_map: dict[date, float], as_of: date, target_days_per_week: int = 7) -> tuple[int, int]:
    """Current and longest consecutive-day streaks."""
    # Walk backwards from as_of; count consecutive days with value > 0
    ...
```

##### [MODIFY] `backend/app/models.py`
Add `current_streak` and `longest_streak` to `SummaryStats` and `OverviewHabitRow`.

##### [MODIFY] `desktop/app.py`
- Overview table: add two new columns **Streak** and **Best**.
- Detail page stat cards: add streak cards next to existing rate cards.

##### [MODIFY] `backend/tests/test_analytics.py`
Add streak tests covering: active streak, broken streak, longest streak tracking.

---

#### 3. Quick-Log Keyboard Shortcuts
Right now every entry requires a mouse click. Add keyboard shortcuts:

| Key | Action |
|-----|--------|
| `Alt+1` … `Alt+9` | Toggle/focus habit 1–9 on the Daily Log page |
| `Alt+T` | Jump to today in the log |
| `Alt+N` | Open "New Habit" dialog |

**Files changed:**

##### [MODIFY] `desktop/app.py`
```python
QShortcut(QKeySequence("Alt+T"), self, activated=lambda: self.log_date_edit.setDate(QDate.currentDate()))
QShortcut(QKeySequence("Alt+N"), self, activated=self._on_new_habit)
```

---

#### 4. Undo Last Entry
A one-step undo for the most recent log toggle on the Daily Log page (stored in memory, not in DB).

**Files changed:**

##### [MODIFY] `desktop/app.py`
Add `self._undo_stack: list[...]` and an **Undo** button in the log page header.

---

#### 5. Improved Empty States
Currently empty pages show plain text. Replace with centered icon + message + action button:
- No habits → "No habits yet" with "+ Create Your First Habit" button.
- No entries in window → "No data for this period" with "Load Demo Data" link.

---

### P1 — New Features (Medium Priority)

#### 6. Goals / Personal Targets per Habit
Allow setting a **daily target value** and a **weekly completion goal** (e.g., "run ≥ 5 km, 4× per week"). Show goal progress on the detail page.

**Schema change (backward-compatible):**
```sql
ALTER TABLE habits ADD COLUMN daily_goal REAL;        -- nullable
ALTER TABLE habits ADD COLUMN weekly_goal_days INTEGER; -- nullable
```

**Files changed:**

##### [MODIFY] `backend/app/db.py`
Add migration in `init_db()`:
```python
for col in [("daily_goal", "REAL"), ("weekly_goal_days", "INTEGER")]:
    if col[0] not in cols:
        conn.execute(f"ALTER TABLE habits ADD COLUMN {col[0]} {col[1]}")
```

##### [MODIFY] `backend/app/models.py`
Add `daily_goal: Optional[float]` and `weekly_goal_days: Optional[int]` to `HabitCreate`, `HabitUpdate`, `HabitOut`.

##### [MODIFY] `desktop/app.py` — `HabitDialog`
Add two new spin-box rows for goal fields (shown for both binary and quantitative).

##### [MODIFY] `backend/app/analytics.py`
Add `goal_hit_rate` to `SummaryStats` (fraction of days goal was met).

##### [MODIFY] `desktop/charts.py` — `TimeSeriesWidget`
Draw the daily goal as a **solid green horizontal line** (alongside the existing amber reference-target line).

---

#### 7. Tags / Multi-Category Labels
Add comma-separated tags to each habit for flexible grouping. **Tags replace the existing `category` field** — the `category` column is hidden from the UI and a new `tags` column takes over (the old column is kept in the DB for backward-compat but no longer exposed).

**Schema change:**
```sql
ALTER TABLE habits ADD COLUMN tags TEXT; -- comma-separated, nullable
```

##### [MODIFY] `desktop/app.py` — `HabitDialog`
Replace the `category_edit` row with a `tags_edit` QLineEdit (placeholder: "fitness, morning, health").

##### [MODIFY] `desktop/app.py` — Sidebar
Add a **Filter by tag** `QComboBox` above the habit list. Selecting a tag filters the sidebar and the Daily Log to that tag.

---

#### 8. Weekly Review Page
A new navigation page (index 6) giving a **week-in-review** summary:
- Completion rates vs. the previous week (↑/↓ arrows).
- Best and worst performing habit this week.
- Recommended focus for next week (lowest 7-day rate).
- Screen-time summary for the week.

**Files changed:**

##### [MODIFY] `desktop/app.py`
- Add `"Weekly Review"` to the nav bar (index 6).
- Add `_build_weekly_review_page()` and `_refresh_weekly_review_page()`.
- Add a `store.get_weekly_review(as_of)` call.

##### [MODIFY] `desktop/store.py`
Add `get_weekly_review(as_of)` returning a dict with per-habit delta, best, worst, recommended.

---

#### 9. Notes / Journal per Entry
Entries already have a `note` field but it's a single-line `QLineEdit`. Upgrade to a richer modal:
- Click a **📝** icon on a log row to open a small text dialog with multi-line input + timestamp.
- Notes are shown as a tooltip on the heatmap cell.

**Files changed:**

##### [MODIFY] `desktop/app.py`
Add `NoteDialog(QDialog)` and a 📝 button per log row.

##### [MODIFY] `desktop/charts.py` — `HeatmapWidget`
Extend tooltip to show the note text if present (note stored in `HeatmapCell`).

##### [MODIFY] `backend/app/models.py`
Add `note: Optional[str]` to `HeatmapCell`.

##### [MODIFY] `desktop/store.py`
Pass notes through to heatmap cells when building analytics output.

---

### P2 — Enhancements (Lower Priority)

#### 10. Light Theme Toggle
Add a `QAction` in a top-right menu (⚙) to switch between dark (current) and light QSS.

#### 11. Screen-Time Daily History Chart
Add a "Screen Time" tab on the Weekly Review page showing a 7-day bar chart of `screen_time_daily.active_seconds` using the existing `TimeSeriesWidget`.

#### 12. Export to PDF / PNG
Allow exporting the current chart as a PNG image using `QWidget.grab()` → `QPixmap.save()`.

#### 13. Habit Reordering via Drag-and-Drop
Add a `display_order` column to `habits` and make the sidebar `QListWidget` accept drag-and-drop reordering.

---

## Mermaid — Component Interaction (after this plan)

```mermaid
flowchart TD
    A["desktop/app.py\nMainWindow"] --> B["desktop/store.py\nHabitStore"]
    A --> C["desktop/charts.py\nChart Widgets"]
    A --> D["desktop/screentime.py\nScreenTimeTracker"]
    A --> E["desktop/autostart.py\nAutostart"]
    A --> F["desktop/tray.py\nTray Icon (NEW)"]
    B --> G["backend/app/analytics.py"]
    B --> H["backend/app/db.py\nSQLite"]
    B --> I["backend/app/notifications.py"]
    G --> J["Models: streak, goals, tags (EXTENDED)"]
```

---

## Verification Plan

### Automated Tests
```bash
# Run full test suite after each P0/P1 feature
pytest backend/tests -q

# New test files to add:
# backend/tests/test_streaks.py
# backend/tests/test_goals.py
```

### Manual Verification
1. Launch `./run.sh` and confirm tray icon appears.
2. Right-click tray → "Show" to restore window; close → verify window hides not quits.
3. Load demo data; confirm Streak column populates in Overview.
4. Create a habit with `daily_goal = 5`; confirm green goal line appears in time-series chart.
5. Add tags to two habits; filter sidebar by tag; confirm only tagged habits appear.
6. Navigate to Weekly Review; confirm ↑/↓ deltas are correct.
7. Add a multi-line note; hover heatmap cell; confirm note in tooltip.
8. Run all keyboard shortcuts `Alt+T`, `Alt+N`.

---

## Execution Order

| Step | Feature | Estimated Size |
|------|---------|----------------|
| 1 | Streak counter (backend + UI) | Medium |
| 2 | Tray icon | Small |
| 3 | Keyboard shortcuts | Small |
| 4 | Goals / targets (schema + UI) | Medium |
| 5 | Tags + sidebar filter | Medium |
| 6 | Weekly Review page | Large |
| 7 | Richer notes / journal | Medium |
| 8 | Improved empty states | Small |
| 9 | Undo last entry | Small |
| 10 | P2 items (screen-time chart, export, reorder) | Varies |

> [!TIP]
> Steps 1–3 can be shipped together in a single commit as they are all independent and low-risk.
> Steps 4–5 share a schema migration and should be one commit.
> Steps 6–7 are independent and can be separate commits.
