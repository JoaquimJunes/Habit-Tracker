from __future__ import annotations

import csv
from datetime import date, datetime, timezone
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
)
from app.notifications import evaluate_notifications
from app.seed import seed_demo_data


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_habit(row) -> HabitOut:
    return HabitOut(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        category=row["category"],
        tracking_type=row["tracking_type"],
        unit=row["unit"],
        reference_target=row["reference_target"],
        target_days_per_week=row["target_days_per_week"],
        notifications_enabled=bool(row["notifications_enabled"]) if "notifications_enabled" in row.keys() else True,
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
                "SELECT * FROM habits ORDER BY archived_at IS NOT NULL, created_at ASC"
                if include_archived
                else "SELECT * FROM habits WHERE archived_at IS NULL ORDER BY created_at ASC"
            )
            return [_row_to_habit(r) for r in conn.execute(q).fetchall()]

    def create_habit(self, payload: HabitCreate) -> HabitOut:
        hid = str(uuid.uuid4())
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO habits (
                    id, name, description, category, tracking_type,
                    unit, reference_target, target_days_per_week, notifications_enabled, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                "SELECT entry_date, value FROM habit_entries WHERE habit_id = ? ORDER BY entry_date ASC",
                (habit_id,),
            ).fetchall()
        return compute_habit_analytics(
            _row_to_habit(h_row),
            [(r["entry_date"], r["value"]) for r in e_rows],
            window=window,
            as_of=date.today(),
        )

    def get_correlations(self, window: str) -> CorrelationsOut:
        habits = self.list_habits(include_archived=False)
        with get_conn() as conn:
            rows = conn.execute("SELECT habit_id, entry_date, value FROM habit_entries").fetchall()
        by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in rows:
            by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return compute_correlations(habits, by_habit, window=window, as_of=date.today())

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

