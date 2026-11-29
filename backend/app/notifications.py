from __future__ import annotations

from datetime import date, datetime, timedelta
import shutil
import subprocess

from .analytics import _linear_slope_per_week
from .models import HabitOut, NotificationItem, NotificationSettings


def _safe_format(template: str, **kwargs: object) -> str:
    """Format user-editable notification templates without crashing on unknown keys."""
    try:
        return template.format(**kwargs)
    except Exception:
        return template


def evaluate_notifications(
    habits: list[HabitOut],
    entries_by_habit: dict[str, list[tuple[str, float]]],
    settings: NotificationSettings,
    as_of: date | None = None,
    current_hour: int | None = None,
) -> list[NotificationItem]:
    """Evaluate missing daily logs and downward-trend / inactivity warnings."""
    if not settings.enabled:
        return []

    today = as_of or date.today()
    hour = current_hour if current_hour is not None else datetime.now().hour
    today_str = today.isoformat()
    items: list[NotificationItem] = []

    eligible = [h for h in habits if h.archived_at is None and h.notifications_enabled]
    if not eligible:
        return []

    # 1. Missing daily data reminder
    if settings.missing_daily_enabled and hour >= settings.missing_daily_after_hour:
        missing_names: list[str] = []
        for h in eligible:
            h_entries = entries_by_habit.get(h.id, [])
            logged_today = any(d[:10] == today_str and v > 0 for d, v in h_entries)
            if not logged_today:
                missing_names.append(h.name)

        if missing_names:
            preview = ", ".join(missing_names[:3])
            if len(missing_names) > 3:
                preview += f" +{len(missing_names) - 3} more"
            msg = _safe_format(
                settings.missing_daily_template,
                date=today_str,
                count=len(missing_names),
                habits=preview,
            )
            items.append(
                NotificationItem(
                    kind="missing_daily",
                    title="Missing Daily Tracking",
                    message=msg,
                )
            )

    # 2. Downward trend / inactivity warning
    if settings.trend_warning_enabled:
        win_days = 14
        start = today - timedelta(days=win_days - 1)
        win_dates = [start + timedelta(days=i) for i in range(win_days)]

        for h in eligible:
            raw = entries_by_habit.get(h.id, [])
            positive_dates = [date.fromisoformat(d[:10]) for d, v in raw if v > 0]
            if not positive_dates:
                continue

            last_active = max(positive_dates)
            days_since = (today - last_active).days
            if days_since < settings.inactivity_days_threshold:
                continue

            entry_map = {date.fromisoformat(d[:10]): float(v) for d, v in raw}
            series_vals = [entry_map.get(d, 0.0) for d in win_dates]
            slope = _linear_slope_per_week(series_vals)

            msg = _safe_format(
                settings.trend_warning_template,
                days=days_since,
                habit=h.name,
                trend=f"{slope:.2f}",
            )
            items.append(
                NotificationItem(
                    kind="trend_warning",
                    title=f"Declining Trend: {h.name}",
                    message=msg,
                    habit_id=h.id,
                    days_since_last=days_since,
                )
            )

    return items


def send_desktop_notification(title: str, message: str) -> bool:
    """Send a native Linux desktop notification via notify-send if available."""
    binary = shutil.which("notify-send")
    if not binary:
        return False
    try:
        subprocess.Popen(
            [binary, "--app-name=Habit Analytics", title, message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception:
        return False
