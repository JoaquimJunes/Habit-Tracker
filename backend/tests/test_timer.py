from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import HabitCreate, TimerSessionCreate
from desktop.store import HabitStore


def test_timer_session_crud_and_tag_filter(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "timer.db"))
    store = HabitStore()

    t0 = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    s1 = store.create_timer_session(
        TimerSessionCreate(
            name="Deep Work",
            tag="coding",
            mode="stopwatch",
            duration_seconds=1500,
            started_at=t0.isoformat(),
            ended_at=(t0 + timedelta(seconds=1500)).isoformat(),
        )
    )
    s2 = store.create_timer_session(
        TimerSessionCreate(
            name="Reading",
            tag="study",
            mode="countdown",
            duration_seconds=1800,
            target_seconds=1800,
            started_at=(t0 + timedelta(hours=1)).isoformat(),
            ended_at=(t0 + timedelta(hours=1, seconds=1800)).isoformat(),
        )
    )

    all_sessions = store.list_timer_sessions()
    assert [s.id for s in all_sessions] == [s2.id, s1.id]
    assert store.list_timer_tags() == ["coding", "study"]

    coding_only = store.list_timer_sessions(tag="coding")
    assert len(coding_only) == 1
    assert coding_only[0].id == s1.id

    store.delete_timer_session(s1.id)
    remaining = store.list_timer_sessions()
    assert [s.id for s in remaining] == [s2.id]


def test_timer_session_auto_logs_and_increments_quantitative_habit(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "timer_habit.db"))
    store = HabitStore()

    habit = store.create_habit(
        HabitCreate(name="Focus", tracking_type="quantitative", unit="min")
    )
    today_str = date.today().isoformat()
    t0 = datetime.now(timezone.utc)

    # First 30-minute session creates today's entry = 30.0
    store.create_timer_session(
        TimerSessionCreate(
            name="Sprint 1",
            tag="work",
            habit_id=habit.id,
            mode="countdown",
            duration_seconds=1800,
            target_seconds=1800,
            started_at=t0.isoformat(),
            ended_at=(t0 + timedelta(seconds=1800)).isoformat(),
        ),
        log_to_habit=True,
    )
    entries = store.get_entries_for_date(today_str)
    assert entries[habit.id][0] == 30.0

    # Second 15.5-minute session increments today's entry to 45.5
    store.create_timer_session(
        TimerSessionCreate(
            name="Sprint 2",
            tag="work",
            habit_id=habit.id,
            mode="stopwatch",
            duration_seconds=930,
            started_at=(t0 + timedelta(minutes=40)).isoformat(),
            ended_at=(t0 + timedelta(minutes=40, seconds=930)).isoformat(),
        ),
        log_to_habit=True,
    )
    entries = store.get_entries_for_date(today_str)
    assert entries[habit.id][0] == 45.5


def test_timer_sessions_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "timer_api.db"))
    client = TestClient(create_app())

    t0 = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)
    resp = client.post(
        "/api/timer-sessions",
        json={
            "name": "API Session",
            "tag": "backend",
            "mode": "stopwatch",
            "duration_seconds": 600,
            "started_at": t0.isoformat(),
            "ended_at": (t0 + timedelta(seconds=600)).isoformat(),
        },
    )
    assert resp.status_code == 201
    created = resp.json()
    assert created["name"] == "API Session"
    assert created["tag"] == "backend"

    list_resp = client.get("/api/timer-sessions", params={"tag": "backend"})
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    del_resp = client.delete(f"/api/timer-sessions/{created['id']}")
    assert del_resp.status_code == 204
    assert client.get("/api/timer-sessions").json() == []
