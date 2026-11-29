from __future__ import annotations

from datetime import date, datetime, timezone


def format_duration(seconds: int) -> str:
    """Format seconds into human-readable duration (e.g., '50m', '1h 15m')."""
    mins = max(0, seconds // 60)
    hours, rem_mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours}h {rem_mins}m" if rem_mins else f"{hours}h"
    return f"{mins}m"


class ScreenTimeTracker:
    """Tracks daily total and continuous active screen time for break reminders.

    Usage in Qt:
        tracker = ScreenTimeTracker()
        # wire a QTimer every TICK_SECONDS to call tracker.tick(TICK_SECONDS)
        # after each tick call tracker.should_notify_break(threshold_minutes)
    """

    TICK_SECONDS: int = 30  # resolution of the ticker

    def __init__(self, initial_daily_seconds: int = 0) -> None:
        self.current_date: str = date.today().isoformat()
        self.daily_seconds: int = max(0, initial_daily_seconds)
        self.continuous_seconds: int = 0
        self.paused: bool = False
        self.break_notified_for_cycle: bool = False

    # ------------------------------------------------------------------
    # Core tracking

    def tick(self, elapsed_seconds: int = TICK_SECONDS, today_str: str | None = None) -> None:
        """Call on every timer tick.  Rolls over to a new day automatically."""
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
        """Call when the user acknowledges the break reminder."""
        self.continuous_seconds = 0
        self.break_notified_for_cycle = False

    # ------------------------------------------------------------------
    # Decision helpers

    def should_notify_break(self, threshold_minutes: int) -> bool:
        """Return True once continuous usage reaches the threshold."""
        if self.paused or self.break_notified_for_cycle:
            return False
        return self.continuous_seconds >= max(1, threshold_minutes) * 60

    def mark_notified(self) -> None:
        """Mark that the break notification was sent for this cycle."""
        self.break_notified_for_cycle = True

    # ------------------------------------------------------------------
    # Persistence helpers (seconds stored in DB via store)

    def to_daily_seconds(self) -> int:
        return self.daily_seconds

    @classmethod
    def from_daily_seconds(cls, seconds: int) -> "ScreenTimeTracker":
        return cls(initial_daily_seconds=seconds)

    # ------------------------------------------------------------------
    # Human-readable

    @property
    def daily_duration(self) -> str:
        return format_duration(self.daily_seconds)

    @property
    def continuous_duration(self) -> str:
        return format_duration(self.continuous_seconds)
