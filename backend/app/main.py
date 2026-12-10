from __future__ import annotations

import csv
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
from typing import Literal, Optional
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from .analytics import (
    WINDOW_TO_DAYS,
    compute_correlations,
    compute_habit_analytics,
    compute_overview,
)
from .db import get_conn, init_db
from .models import (
    CorrelationsOut,
    EntryOut,
    EntryUpsert,
    HabitAnalyticsOut,
    HabitCreate,
    HabitOut,
    HabitUpdate,
    ImportPayload,
    OverviewOut,
    TimerSessionCreate,
    TimerSessionOut,
)
from .seed import seed_demo_data

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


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


def _row_to_entry(row) -> EntryOut:
    return EntryOut(
        id=row["id"],
        habit_id=row["habit_id"],
        entry_date=row["entry_date"],
        value=row["value"],
        note=row["note"],
        updated_at=row["updated_at"],
    )


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(title="Habit Analytics", version="0.1.0")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/habits", response_model=list[HabitOut])
    def list_habits(include_archived: bool = False) -> list[HabitOut]:
        with get_conn() as conn:
            if include_archived:
                rows = conn.execute(
                    "SELECT * FROM habits ORDER BY archived_at IS NOT NULL, display_order ASC, created_at ASC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM habits WHERE archived_at IS NULL ORDER BY display_order ASC, created_at ASC"
                ).fetchall()
        return [_row_to_habit(r) for r in rows]

    @app.post("/api/habits", response_model=HabitOut, status_code=201)
    def create_habit(payload: HabitCreate) -> HabitOut:
        habit_id = str(uuid.uuid4())
        created_at = _now_iso()
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO habits (
                    id, name, description, category, tracking_type,
                    unit, reference_target, target_days_per_week,
                    daily_goal, weekly_goal_days, tags, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    habit_id,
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
                    created_at,
                ),
            )
            row = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return _row_to_habit(row)

    @app.patch("/api/habits/{habit_id}", response_model=HabitOut)
    def update_habit(habit_id: str, payload: HabitUpdate) -> HabitOut:
        with get_conn() as conn:
            existing = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail="Habit not found")

            updates: dict[str, object] = {}
            data = payload.model_dump(exclude_unset=True)
            if "archived" in data:
                updates["archived_at"] = _now_iso() if data.pop("archived") else None
            updates.update(data)

            if updates:
                set_clause = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(
                    f"UPDATE habits SET {set_clause} WHERE id = ?",
                    (*updates.values(), habit_id),
                )
            row = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return _row_to_habit(row)

    @app.delete("/api/habits/{habit_id}", status_code=204)
    def delete_habit(habit_id: str) -> Response:
        with get_conn() as conn:
            cur = conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Habit not found")
        return Response(status_code=204)

    @app.get("/api/entries", response_model=list[EntryOut])
    def list_entries_for_date(
        entry_date: str = Query(alias="date", default_factory=lambda: date.today().isoformat()),
    ) -> list[EntryOut]:
        try:
            date.fromisoformat(entry_date)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date format, expected YYYY-MM-DD") from exc
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM habit_entries WHERE entry_date = ?",
                (entry_date,),
            ).fetchall()
        return [_row_to_entry(r) for r in rows]

    @app.put("/api/habits/{habit_id}/entries/{entry_date}", response_model=EntryOut)
    def upsert_entry(habit_id: str, entry_date: str, payload: EntryUpsert) -> EntryOut:
        try:
            date.fromisoformat(entry_date)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date format, expected YYYY-MM-DD") from exc

        now = _now_iso()
        with get_conn() as conn:
            habit = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
            if not habit:
                raise HTTPException(status_code=404, detail="Habit not found")

            val = 1.0 if (habit["tracking_type"] == "binary" and payload.value > 0) else float(payload.value)
            entry_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO habit_entries (id, habit_id, entry_date, value, note, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(habit_id, entry_date) DO UPDATE SET
                    value = excluded.value,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (entry_id, habit_id, entry_date, val, payload.note, now),
            )
            row = conn.execute(
                "SELECT * FROM habit_entries WHERE habit_id = ? AND entry_date = ?",
                (habit_id, entry_date),
            ).fetchone()
        return _row_to_entry(row)

    @app.delete("/api/habits/{habit_id}/entries/{entry_date}", status_code=204)
    def delete_entry(habit_id: str, entry_date: str) -> Response:
        with get_conn() as conn:
            conn.execute(
                "DELETE FROM habit_entries WHERE habit_id = ? AND entry_date = ?",
                (habit_id, entry_date),
            )
        return Response(status_code=204)

    @app.get("/api/overview", response_model=OverviewOut)
    def get_overview(as_of: Optional[str] = None) -> OverviewOut:
        ref_date = date.fromisoformat(as_of) if as_of else date.today()
        with get_conn() as conn:
            habit_rows = conn.execute(
                "SELECT * FROM habits WHERE archived_at IS NULL ORDER BY created_at ASC"
            ).fetchall()
            entry_rows = conn.execute(
                "SELECT habit_id, entry_date, value FROM habit_entries"
            ).fetchall()

        habits = [_row_to_habit(r) for r in habit_rows]
        entries_by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in entry_rows:
            entries_by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return compute_overview(habits, entries_by_habit, as_of=ref_date)

    @app.get("/api/habits/{habit_id}/analytics", response_model=HabitAnalyticsOut)
    def get_habit_analytics(
        habit_id: str,
        window: str = "30d",
        as_of: Optional[str] = None,
    ) -> HabitAnalyticsOut:
        if window not in WINDOW_TO_DAYS:
            raise HTTPException(status_code=400, detail=f"Unsupported window: {window}")
        ref_date = date.fromisoformat(as_of) if as_of else date.today()

        with get_conn() as conn:
            h_row = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
            if not h_row:
                raise HTTPException(status_code=404, detail="Habit not found")
            e_rows = conn.execute(
                "SELECT entry_date, value FROM habit_entries WHERE habit_id = ? ORDER BY entry_date ASC",
                (habit_id,),
            ).fetchall()

        habit = _row_to_habit(h_row)
        entries = [(r["entry_date"], r["value"]) for r in e_rows]
        return compute_habit_analytics(habit, entries, window=window, as_of=ref_date)

    @app.get("/api/correlations", response_model=CorrelationsOut)
    def get_correlations(window: str = "90d", as_of: Optional[str] = None) -> CorrelationsOut:
        if window not in WINDOW_TO_DAYS:
            raise HTTPException(status_code=400, detail=f"Unsupported window: {window}")
        ref_date = date.fromisoformat(as_of) if as_of else date.today()
        with get_conn() as conn:
            habit_rows = conn.execute(
                "SELECT * FROM habits WHERE archived_at IS NULL ORDER BY created_at ASC"
            ).fetchall()
            entry_rows = conn.execute(
                "SELECT habit_id, entry_date, value FROM habit_entries"
            ).fetchall()
        habits = [_row_to_habit(r) for r in habit_rows]
        entries_by_habit: dict[str, list[tuple[str, float]]] = {}
        for r in entry_rows:
            entries_by_habit.setdefault(r["habit_id"], []).append((r["entry_date"], r["value"]))
        return compute_correlations(habits, entries_by_habit, window=window, as_of=ref_date)

    @app.post("/api/demo/seed")
    def load_demo_data() -> dict[str, int]:
        with get_conn() as conn:
            return seed_demo_data(conn)

    @app.post("/api/import")
    def import_data(payload: ImportPayload) -> dict[str, int]:
        habits_added = 0
        entries_added = 0
        now = _now_iso()
        with get_conn() as conn:
            for h in payload.habits:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO habits (
                        id, name, description, category, tracking_type,
                        unit, reference_target, target_days_per_week, created_at, archived_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        h["id"],
                        h["name"],
                        h.get("description"),
                        h.get("category"),
                        h["tracking_type"],
                        h.get("unit"),
                        h.get("reference_target"),
                        h.get("target_days_per_week", 7),
                        h.get("created_at", now),
                        h.get("archived_at"),
                    ),
                )
                habits_added += cur.rowcount
            for e in payload.entries:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO habit_entries (
                        id, habit_id, entry_date, value, note, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        e.get("id", str(uuid.uuid4())),
                        e["habit_id"],
                        e["entry_date"],
                        float(e["value"]),
                        e.get("note"),
                        e.get("updated_at", now),
                    ),
                )
                entries_added += cur.rowcount
        return {"habits_imported": habits_added, "entries_imported": entries_added}

    @app.get("/api/export")
    def export_data(fmt: Literal["csv", "json"] = Query(alias="format", default="json")) -> Response:
        with get_conn() as conn:
            habits = [dict(r) for r in conn.execute("SELECT * FROM habits ORDER BY created_at ASC").fetchall()]
            entries = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT e.*, h.name AS habit_name, h.tracking_type, h.unit
                    FROM habit_entries e
                    JOIN habits h ON h.id = e.habit_id
                    ORDER BY e.entry_date ASC, h.name ASC
                    """
                ).fetchall()
            ]

        if fmt == "json":
            payload = json.dumps({"habits": habits, "entries": entries}, indent=2)
            return Response(
                content=payload,
                media_type="application/json",
                headers={"Content-Disposition": 'attachment; filename="habit-analytics-export.json"'},
            )

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["entry_date", "habit_id", "habit_name", "tracking_type", "value", "unit", "note"])
        for e in entries:
            writer.writerow([
                e["entry_date"],
                e["habit_id"],
                e["habit_name"],
                e["tracking_type"],
                e["value"],
                e["unit"] or "",
                e["note"] or "",
            ])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="habit-analytics-export.csv"'},
        )

    @app.get("/api/timer-sessions", response_model=list[TimerSessionOut])
    def list_timer_sessions(
        limit: int = Query(default=100, ge=1, le=500),
        tag: Optional[str] = Query(default=None),
    ) -> list[TimerSessionOut]:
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
        return [TimerSessionOut(**dict(r)) for r in rows]

    @app.post("/api/timer-sessions", response_model=TimerSessionOut, status_code=201)
    def create_timer_session(payload: TimerSessionCreate) -> TimerSessionOut:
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
            row = conn.execute(
                "SELECT * FROM timer_sessions WHERE id = ?", (session_id,)
            ).fetchone()
        return TimerSessionOut(**dict(row))

    @app.delete("/api/timer-sessions/{session_id}", status_code=204)
    def delete_timer_session(session_id: str) -> Response:
        with get_conn() as conn:
            cur = conn.execute("DELETE FROM timer_sessions WHERE id = ?", (session_id,))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Timer session not found")
        return Response(status_code=204)

    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(str(FRONTEND_DIR / "index.html"))

    return app


app = create_app()
