from datetime import date, timedelta

from app.models import HabitOut, NotificationSettings
from app.notifications import evaluate_notifications


def _habit(hid: str = "h1", name: str = "Deep Work", notifications_enabled: bool = True) -> HabitOut:
    return HabitOut(
        id=hid,
        name=name,
        description=None,
        category="Focus",
        tracking_type="binary",
        unit=None,
        reference_target=None,
        target_days_per_week=7,
        notifications_enabled=notifications_enabled,
        created_at="2026-01-01T00:00:00+00:00",
        archived_at=None,
    )


def test_missing_daily_and_trend_warning():
    today = date(2026, 11, 29)
    h = _habit("h1", "Reading")
    # Active 8..10 days ago, then inactive for 4 days -> declining trend & inactivity >= 3
    entries = {
        "h1": [
            ((today - timedelta(days=9)).isoformat(), 1.0),
            ((today - timedelta(days=8)).isoformat(), 1.0),
            ((today - timedelta(days=7)).isoformat(), 1.0),
            ((today - timedelta(days=4)).isoformat(), 1.0),
        ]
    }
    settings = NotificationSettings(
        enabled=True,
        missing_daily_enabled=True,
        missing_daily_after_hour=18,
        trend_warning_enabled=True,
        inactivity_days_threshold=3,
    )

    items = evaluate_notifications([h], entries, settings, as_of=today, current_hour=19)
    kinds = {i.kind: i for i in items}
    assert "missing_daily" in kinds
    assert "Reading" in kinds["missing_daily"].message
    assert "trend_warning" in kinds
    assert "4 days" in kinds["trend_warning"].message
    assert "Reading" in kinds["trend_warning"].message

    # Before reminder hour -> no missing_daily
    items_early = evaluate_notifications([h], entries, settings, as_of=today, current_hour=10)
    assert all(i.kind != "missing_daily" for i in items_early)


def test_disable_global_or_per_habit_and_custom_template():
    today = date(2026, 11, 29)
    h_muted = _habit("h1", "Muted Habit", notifications_enabled=False)
    h_active = _habit("h2", "Meditation", notifications_enabled=True)
    entries = {
        "h1": [((today - timedelta(days=6)).isoformat(), 1.0)],
        "h2": [((today - timedelta(days=5)).isoformat(), 1.0)],
    }

    # Global disable
    off = NotificationSettings(enabled=False)
    assert evaluate_notifications([h_muted, h_active], entries, off, as_of=today, current_hour=20) == []

    # Per-habit mute + custom template
    custom = NotificationSettings(
        enabled=True,
        missing_daily_enabled=False,
        trend_warning_enabled=True,
        inactivity_days_threshold=4,
        trend_warning_template="Alert: {habit} paused for {days}d.",
    )
    items = evaluate_notifications([h_muted, h_active], entries, custom, as_of=today, current_hour=20)
    assert len(items) == 1
    assert items[0].habit_id == "h2"
    assert items[0].message == "Alert: Meditation paused for 5d."
