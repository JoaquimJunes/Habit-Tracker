from __future__ import annotations

from datetime import date


def format_duration(seconds: int) -> str:
    """Format seconds into human-readable duration (e.g., '50m', '1h 15m')."""
    mins = max(0, seconds // 60)
    hours, rem_mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours}h {rem_mins}m" if rem_mins else f"{hours}h"
    return f"{mins}m"


class ScreenTimeTracker:
    """Tracks daily total and continuous active screen time for break reminders."""

    def __init__(self, initial_daily_seconds: int = 0) -> None:
        self.current_date: str = date.today().isoformat()
        self.daily_seconds: int = max(0, initial_daily_seconds)
        self.continuous_seconds: int = 0
        self.paused: bool = False
        self.break_notified_for_cycle: bool = False

    def tick(self, elapsed_seconds: int, today_str: str | None = None) -> None:
        today = today_str or date.today().isoformat()
        if today != self.current_date:
            self.current_date = today
            self.daily_seconds = 0
            self.continuous_seconds = 0
            self.break_notified_for_cycle = False

        if not self.paused and elapsed_seconds > 0:
            self.daily_seconds += elapsed_seconds
            self.continuous_seconds += elapsed_seconds

    def reset_break(self) -> None:
        self.continuous_seconds = 0
        self.break_notified_for_cycle = False

    def should_notify_break(self, threshold_minutes: int) -> bool:
        if self.paused or self.break_notified_for_cycle:
            return False
        return self.continuous_seconds >= max(1, threshold_minutes) * 60
