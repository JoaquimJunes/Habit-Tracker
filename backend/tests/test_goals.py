from datetime import date, timedelta

from app.analytics import compute_habit_analytics
from app.models import HabitCreate, HabitOut
from desktop.store import HabitStore


def _quant_habit(daily_goal: float | None = 5.0) -> HabitOut:
    return HabitOut(
        id="hg1",
        name="Running",
        description=None,
        category=None,
        tracking_type="quantitative",
        unit="km",
        reference_target=5.0,
        target_days_per_week=7,
        daily_goal=daily_goal,
        weekly_goal_days=4,
        tags="fitness, cardio",
        created_at="2026-01-01T00:00:00+00:00",
        archived_at=None,
    )


def test_goal_hit_rate_and_heatmap_notes():
    as_of = date(2026, 3, 10)
    # 30-day window: 10 days >= 5.0 km, 5 days < 5.0 km -> goal_hit_rate = 10/30
    entries = [((as_of - timedelta(days=i)).isoformat(), 6.0 if i < 10 else 3.0) for i in range(15)]
    notes = {as_of.isoformat(): "Felt great on the morning run"}

    res = compute_habit_analytics(_quant_habit(5.0), entries, window="30d", as_of=as_of, notes_by_date=notes)
    assert res.stats.goal_hit_rate is not None
    assert abs(res.stats.goal_hit_rate - 10 / 30) < 1e-3
    assert res.heatmap[-1].date == as_of.isoformat()
    assert res.heatmap[-1].note == "Felt great on the morning run"

    # Without daily_goal, goal_hit_rate is None
    res_no_goal = compute_habit_analytics(_quant_habit(None), entries, window="30d", as_of=as_of)
    assert res_no_goal.stats.goal_hit_rate is None


def test_store_goals_tags_and_weekly_review(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_DB_PATH", str(tmp_path / "test_habits.db"))
    store = HabitStore()
    h = store.create_habit(
        HabitCreate(
            name="Read",
            tracking_type="quantitative",
            unit="pages",
            daily_goal=20.0,
            weekly_goal_days=5,
            tags="learning, evening",
        )
    )
    assert h.daily_goal == 20.0
    assert h.weekly_goal_days == 5
    assert h.tags == "learning, evening"

    today = date(2026, 3, 10)
    for offset in range(7):
        store.upsert_entry(h.id, (today - timedelta(days=offset)).isoformat(), 25.0, "Good session" if offset == 0 else None)

    rev = store.get_weekly_review(as_of=today)
    assert rev["best"] is not None
    assert rev["best"]["habit"].id == h.id
    assert rev["best"]["this_week_rate"] == 1.0
    assert rev["best"]["prev_week_rate"] == 0.0
    assert rev["best"]["delta"] == 1.0
