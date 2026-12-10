from __future__ import annotations

import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import uuid

from app.analytics import compute_correlations, compute_habit_analytics, compute_overview
from app.db import get_conn, init_db
from app.models import (
    CorrelationsOut,
    HabitAnalyticsOut,
    HabitCreate,
    HabitOut,
    HabitUpdate,
    NotificationItem,
    NotificationSettings,
    OverviewOut,
    TimerSessionCreate,
    TimerSessionOut,
)
from app.notifications import evaluate_notifications
from app.seed import seed_demo_data


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_habit(row) -> HabitOut:
    keys = set(row.keys())
    return HabitOut(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        category=row["category"],
        tracking_type=row["tracking_type"],
        unit=row["unit"],
        reference_target=row["reference_target"],
        target_days_per_week=row["target_days_per_week"],
        daily_goal=row["daily_goal"] if "daily_goal" in keys else None,
        weekly_goal_days=row["weekly_goal_days"] if "weekly_goal_days" in keys else None,
        tags=row["tags"] if "tags" in keys else None,
        display_order=int(row["display_order"]) if "display_order" in keys and row["display_order"] is not None else 0,
        notifications_enabled=bool(row["notifications_enabled"]) if "notifications_enabled" in keys else True,
        created_at=row["created_at"],
        archived_at=row["archived_at"],
    )


class HabitStore:
    """Direct SQLite + analytics store for the native Linux desktop app."""

    def __init__(self) -> None:
        init_db()

    def list_habits(self, include_archived: bool = False) -> list[HabitOut]:
        with get_conn() as conn:
            q = (
                "SELECT * FROM habits ORDER BY archived_at IS NOT NULL, display_order ASC, created_at ASC"
                if include_archived
                else "SELECT * FROM habits WHERE archived_at IS NULL ORDER BY display_order ASC, created_at ASC"
            )
            return [_row_to_habit(r) for r in conn.execute(q).fetchall()]

    def reorder_habits(self, habit_ids: list[str]) -> None:
        """Persist custom display order for habits."""
        with get_conn() as conn:
            for idx, hid in enumerate(habit_ids):
                conn.execute(
                    "UPDATE habits SET display_order = ? WHERE id = ?",
                    (idx, hid),
                )

    def create_habit(self, payload: HabitCreate) -> HabitOut:
        hid = str(uuid.uuid4())
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO habits (
                    id, name, description, category, tracking_type,
                    unit, reference_target, target_days_per_week,
                    daily_goal, weekly_goal_days, tags, notifications_enabled, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hid,
                    payload.name,
                    payload.description,
                    payload.category,
                    payload.tracking_type,
                    payload.unit if payload.tracking_type == "quantitative" else None,
                    payload.reference_target if payload.tracking_type == "quantitative" else None,
                    payload.target_days_per_week,
                    payload.daily_goal,
                    payload.weekly_goal_days,
                    payload.tags,
                    1 if payload.notifications_enabled else 0,
                    _now_iso(),
                ),
            )
            row = conn.execute("SELECT * FROM habits WHERE id = ?", (hid,)).fetchone()
        return _row_to_habit(row)

    def update_habit(self, habit_id: str, payload: HabitUpdate) -> HabitOut:
        with get_conn() as conn:
            data = payload.model_dump(exclude_unset=True)
            updates: dict[str, object] = {}
            if "archived" in data:
                updates["archived_at"] = _now_iso() if data.pop("archived") else None
            updates.update(data)
            if "notifications_enabled" in updates:
                updates["notifications_enabled"] = 1 if updates["notifications_enabled"] else 0
            if updates:
                clause = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE habits SET {clause} WHERE id = ?", (*updates.values(), habit_id))
            row = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return _row_to_habit(row)

    def delete_habit(self, habit_id: str) -> None:
        with get_conn() as conn:
            conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))

    def get_entries_for_date(self, entry_date: str) -> dict[str, tuple[float, str | None]]:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT habit_id, value, note FROM habit_entries WHERE entry_date = ?",
                (entry_date,),
            ).fetchall()
        return {r["habit_id"]: (float(r["value"]), r["note"]) for r in rows}

    def upsert_entry(self, habit_id: str, entry_date: str, value: float, note: str | None) -> None:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO habit_entries (id, habit_id, entry_date, value, note, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(habit_id, entry_date) DO UPDATE SET
                    value = excluded.value,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (str(uuid.uuid4()), habit_id, entry_date, float(value), note, _now_iso()),
            )

    def delete_entry(self, habit_id: str, entry_date: str) -> None:
        with get_conn() as conn:
            conn.execute(
                "DELETE FROM habit_entries WHERE habit_id = ? AND entry_date = ?",
                (habit_id, entry_date),
            )

    def get_overview(self) -> OverviewOut:
        habits = self.list_habits(include_archived=False)
        with get_conn() as conn:
            rows = conn.execute("SELECT habit_id, entry_date, value FROM habit_entries").fetchall()
        by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in rows:
            by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return compute_overview(habits, by_habit, as_of=date.today())

    def get_habit_analytics(self, habit_id: str, window: str) -> HabitAnalyticsOut:
        with get_conn() as conn:
            h_row = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
            e_rows = conn.execute(
                "SELECT entry_date, value, note FROM habit_entries WHERE habit_id = ? ORDER BY entry_date ASC",
                (habit_id,),
            ).fetchall()
        notes_by_date = {r["entry_date"]: r["note"] for r in e_rows if r["note"]}
        return compute_habit_analytics(
            _row_to_habit(h_row),
            [(r["entry_date"], r["value"]) for r in e_rows],
            window=window,
            as_of=date.today(),
            notes_by_date=notes_by_date,
        )

    def get_correlations(self, window: str) -> CorrelationsOut:
        habits = self.list_habits(include_archived=False)
        with get_conn() as conn:
            rows = conn.execute("SELECT habit_id, entry_date, value FROM habit_entries").fetchall()
        by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in rows:
            by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return compute_correlations(habits, by_habit, window=window, as_of=date.today())

    def get_weekly_review(self, as_of: date | None = None) -> dict:
        """Compute week-in-review rates vs. previous week, best/worst, and screen time."""
        today = as_of or date.today()
        this_start = today - timedelta(days=6)
        prev_start = today - timedelta(days=13)
        habits = self.list_habits(include_archived=False)

        with get_conn() as conn:
            e_rows = conn.execute(
                "SELECT habit_id, entry_date, value FROM habit_entries WHERE entry_date >= ? AND entry_date <= ?",
                (prev_start.isoformat(), today.isoformat()),
            ).fetchall()
            st_row = conn.execute(
                "SELECT COALESCE(SUM(active_seconds), 0) AS total_secs FROM screen_time_daily WHERE entry_date >= ? AND entry_date <= ?",
                (this_start.isoformat(), today.isoformat()),
            ).fetchone()

        active_dates_by_habit: dict[str, set[str]] = {}
        for r in e_rows:
            if float(r["value"]) > 0:
                active_dates_by_habit.setdefault(r["habit_id"], set()).add(r["entry_date"])

        this_dates = {(this_start + timedelta(days=i)).isoformat() for i in range(7)}
        prev_dates = {(prev_start + timedelta(days=i)).isoformat() for i in range(7)}

        rows: list[dict] = []
        for h in habits:
            ad = active_dates_by_habit.get(h.id, set())
            this_rate = len(ad & this_dates) / 7.0
            prev_rate = len(ad & prev_dates) / 7.0
            rows.append(
                {
                    "habit": h,
                    "this_week_rate": this_rate,
                    "prev_week_rate": prev_rate,
                    "delta": this_rate - prev_rate,
                }
            )

        best = max(rows, key=lambda r: r["this_week_rate"]) if rows else None
        worst = min(rows, key=lambda r: r["this_week_rate"]) if rows else None
        weekly_screen_seconds = int(st_row["total_secs"]) if st_row else 0

        return {
            "as_of": today.isoformat(),
            "start_date": this_start.isoformat(),
            "rows": rows,
            "best": best,
            "worst": worst,
            "recommended": worst,
            "weekly_screen_seconds": weekly_screen_seconds,
        }

    def seed_demo(self) -> dict[str, int]:
        with get_conn() as conn:
            return seed_demo_data(conn)

    def export_json(self, path: Path) -> None:
        with get_conn() as conn:
            habits = [dict(r) for r in conn.execute("SELECT * FROM habits ORDER BY created_at ASC").fetchall()]
            entries = [dict(r) for r in conn.execute("SELECT * FROM habit_entries ORDER BY entry_date ASC").fetchall()]
        path.write_text(json.dumps({"habits": habits, "entries": entries}, indent=2), encoding="utf-8")

    def export_csv(self, path: Path) -> None:
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT e.entry_date, e.habit_id, h.name AS habit_name, h.tracking_type, e.value, h.unit, e.note
                FROM habit_entries e JOIN habits h ON h.id = e.habit_id
                ORDER BY e.entry_date ASC, h.name ASC
                """
            ).fetchall()
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["entry_date", "habit_id", "habit_name", "tracking_type", "value", "unit", "note"])
            for r in rows:
                writer.writerow([r["entry_date"], r["habit_id"], r["habit_name"], r["tracking_type"], r["value"], r["unit"] or "", r["note"] or ""])

    def import_json(self, path: Path) -> tuple[int, int]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        habits_added = 0
        entries_added = 0
        now = _now_iso()
        with get_conn() as conn:
            for h in payload.get("habits", []):
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO habits (
                        id, name, description, category, tracking_type,
                        unit, reference_target, target_days_per_week, created_at, archived_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        h["id"], h["name"], h.get("description"), h.get("category"),
                        h["tracking_type"], h.get("unit"), h.get("reference_target"),
                        h.get("target_days_per_week", 7), h.get("created_at", now), h.get("archived_at"),
                    ),
                )
                habits_added += cur.rowcount
            for e in payload.get("entries", []):
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO habit_entries (
                        id, habit_id, entry_date, value, note, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        e.get("id", str(uuid.uuid4())), e["habit_id"], e["entry_date"],
                        float(e["value"]), e.get("note"), e.get("updated_at", now),
                    ),
                )
                entries_added += cur.rowcount
        return habits_added, entries_added

    def get_notification_settings(self) -> NotificationSettings:
        with get_conn() as conn:
            rows = conn.execute("SELECT key, value FROM notification_settings").fetchall()
        if not rows:
            return NotificationSettings()
        raw = {r["key"]: json.loads(r["value"]) for r in rows}
        return NotificationSettings(**raw)

    def save_notification_settings(self, settings: NotificationSettings) -> None:
        data = settings.model_dump()
        with get_conn() as conn:
            for k, v in data.items():
                conn.execute(
                    """
                    INSERT INTO notification_settings (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    (k, json.dumps(v)),
                )

    def get_active_notifications(self) -> list[NotificationItem]:
        settings = self.get_notification_settings()
        habits = self.list_habits(include_archived=False)
        with get_conn() as conn:
            rows = conn.execute("SELECT habit_id, entry_date, value FROM habit_entries").fetchall()
        by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in rows:
            by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return evaluate_notifications(habits, by_habit, settings)

    # ------------------------------------------------------------------
    # Screen-time persistence

    def load_today_screen_seconds(self) -> int:
        """Return the number of active seconds stored for today."""
        today = date.today().isoformat()
        with get_conn() as conn:
            row = conn.execute(
                "SELECT active_seconds FROM screen_time_daily WHERE entry_date = ?", (today,)
            ).fetchone()
        return int(row["active_seconds"]) if row else 0

    def save_today_screen_seconds(self, seconds: int) -> None:
        """Persist today's accumulated active seconds."""
        today = date.today().isoformat()
        now = _now_iso()
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO screen_time_daily (entry_date, active_seconds, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(entry_date) DO UPDATE SET
                    active_seconds = excluded.active_seconds,
                    updated_at = excluded.updated_at
                """,
                (today, max(0, seconds), now),
            )

    def get_screen_time_history(self, days: int = 7) -> list[tuple[str, int]]:
        """Return (YYYY-MM-DD, active_seconds) for the last `days` days, oldest first."""
        end_d = date.today()
        start_d = end_d - timedelta(days=days - 1)
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT entry_date, active_seconds FROM screen_time_daily WHERE entry_date >= ? AND entry_date <= ?",
                (start_d.isoformat(), end_d.isoformat()),
            ).fetchall()
        by_day = {r["entry_date"]: int(r["active_seconds"]) for r in rows}
        return [
            ((start_d + timedelta(days=i)).isoformat(), by_day.get((start_d + timedelta(days=i)).isoformat(), 0))
            for i in range(days)
        ]

    # ------------------------------------------------------------------
    # Timer sessions

    def create_timer_session(
        self, payload: TimerSessionCreate, log_to_habit: bool = True
    ) -> TimerSessionOut:
        """Persist a completed timer session and optionally log minutes to a linked quantitative habit."""
        session_id = str(uuid.uuid4())
        tag = payload.tag.strip() if payload.tag else None
        tag = tag or None
        note = payload.note.strip() if payload.note else None
        note = note or None

        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO timer_sessions (
                    id, name, tag, habit_id, mode, duration_seconds,
                    target_seconds, started_at, ended_at, note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    payload.name.strip(),
                    tag,
                    payload.habit_id,
                    payload.mode,
                    payload.duration_seconds,
                    payload.target_seconds,
                    payload.started_at,
                    payload.ended_at,
                    note,
                ),
            )

            if log_to_habit and payload.habit_id:
                habit_row = conn.execute(
                    "SELECT id, tracking_type FROM habits WHERE id = ?",
                    (payload.habit_id,),
                ).fetchone()
                if habit_row and habit_row["tracking_type"] == "quantitative":
                    minutes = round(payload.duration_seconds / 60.0, 2)
                    today_str = date.today().isoformat()
                    existing = conn.execute(
                        "SELECT id, value, note FROM habit_entries WHERE habit_id = ? AND entry_date = ?",
                        (payload.habit_id, today_str),
                    ).fetchone()
                    now = _now_iso()
                    if existing:
                        new_val = round(float(existing["value"]) + minutes, 2)
                        conn.execute(
                            "UPDATE habit_entries SET value = ?, updated_at = ? WHERE id = ?",
                            (new_val, now, existing["id"]),
                        )
                    else:
                        conn.execute(
                            """
                            INSERT INTO habit_entries (id, habit_id, entry_date, value, note, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (str(uuid.uuid4()), payload.habit_id, today_str, minutes, None, now),
                        )

            row = conn.execute(
                "SELECT * FROM timer_sessions WHERE id = ?", (session_id,)
            ).fetchone()

        return TimerSessionOut(
            id=row["id"],
            name=row["name"],
            tag=row["tag"],
            habit_id=row["habit_id"],
            mode=row["mode"],
            duration_seconds=row["duration_seconds"],
            target_seconds=row["target_seconds"],
            started_at=row["started_at"],
            ended_at=row["ended_at"],
            note=row["note"],
        )

    def list_timer_sessions(
        self, limit: int = 100, tag: str | None = None
    ) -> list[TimerSessionOut]:
        """Return recent timer sessions, optionally filtered by tag."""
        with get_conn() as conn:
            if tag:
                rows = conn.execute(
                    "SELECT * FROM timer_sessions WHERE tag = ? ORDER BY started_at DESC LIMIT ?",
                    (tag, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM timer_sessions ORDER BY started_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [
            TimerSessionOut(
                id=r["id"],
                name=r["name"],
                tag=r["tag"],
                habit_id=r["habit_id"],
                mode=r["mode"],
                duration_seconds=r["duration_seconds"],
                target_seconds=r["target_seconds"],
                started_at=r["started_at"],
                ended_at=r["ended_at"],
                note=r["note"],
            )
            for r in rows
        ]

    def delete_timer_session(self, session_id: str) -> None:
        """Delete a timer session by ID."""
        with get_conn() as conn:
            conn.execute("DELETE FROM timer_sessions WHERE id = ?", (session_id,))

    def list_timer_tags(self) -> list[str]:
        """Return sorted distinct non-empty timer session tags."""
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT DISTINCT tag FROM timer_sessions WHERE tag IS NOT NULL AND TRIM(tag) != '' ORDER BY tag ASC"
            ).fetchall()
        return [r["tag"] for r in rows]

