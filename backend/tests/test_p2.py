from __future__ import annotations

from datetime import date, timedelta

from app.db import get_conn
from app.models import HabitCreate
from desktop.store import HabitStore


def test_reorder_habits_persists_display_order(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "reorder.db"))
    store = HabitStore()

    h1 = store.create_habit(HabitCreate(name="First", tracking_type="binary"))
    h2 = store.create_habit(HabitCreate(name="Second", tracking_type="binary"))
    h3 = store.create_habit(HabitCreate(name="Third", tracking_type="binary"))

    assert [h.id for h in store.list_habits()] == [h1.id, h2.id, h3.id]

    store.reorder_habits([h3.id, h1.id, h2.id])
    reordered = store.list_habits()
    assert [h.id for h in reordered] == [h3.id, h1.id, h2.id]
    assert [h.display_order for h in reordered] == [0, 1, 2]


def test_get_screen_time_history_returns_7_days(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "screentime.db"))
    store = HabitStore()

    today = date.today()
    two_days_ago = (today - timedelta(days=2)).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO screen_time_daily (entry_date, active_seconds, updated_at) VALUES (?, ?, ?)",
            (two_days_ago, 3600, "2026-12-07T12:00:00Z"),
        )
    store.save_today_screen_seconds(1800)

    history = store.get_screen_time_history(days=7)
    assert len(history) == 7
    assert history[-1] == (today.isoformat(), 1800)
    assert history[-3] == (two_days_ago, 3600)
    assert history[0][1] == 0
