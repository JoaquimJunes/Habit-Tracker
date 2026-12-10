from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


TrackingType = Literal["binary", "quantitative"]


class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    category: Optional[str] = Field(default=None, max_length=60)
    tracking_type: TrackingType
    unit: Optional[str] = Field(default=None, max_length=30)
    reference_target: Optional[float] = Field(default=None, gt=0)
    target_days_per_week: int = Field(default=7, ge=1, le=7)
    daily_goal: Optional[float] = Field(default=None, gt=0)
    weekly_goal_days: Optional[int] = Field(default=None, ge=1, le=7)
    tags: Optional[str] = Field(default=None, max_length=200)
    notifications_enabled: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Habit name cannot be empty")
        return stripped


class HabitUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    category: Optional[str] = Field(default=None, max_length=60)
    unit: Optional[str] = Field(default=None, max_length=30)
    reference_target: Optional[float] = Field(default=None, gt=0)
    target_days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    daily_goal: Optional[float] = Field(default=None, gt=0)
    weekly_goal_days: Optional[int] = Field(default=None, ge=1, le=7)
    tags: Optional[str] = Field(default=None, max_length=200)
    notifications_enabled: Optional[bool] = None
    archived: Optional[bool] = None


class HabitOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    category: Optional[str]
    tracking_type: TrackingType
    unit: Optional[str]
    reference_target: Optional[float]
    target_days_per_week: int
    daily_goal: Optional[float] = None
    weekly_goal_days: Optional[int] = None
    tags: Optional[str] = None
    display_order: int = 0
    notifications_enabled: bool = True
    created_at: str
    archived_at: Optional[str]


class EntryUpsert(BaseModel):
    value: float = Field(ge=0)
    note: Optional[str] = Field(default=None, max_length=1000)


class EntryOut(BaseModel):
    id: str
    habit_id: str
    entry_date: str
    value: float
    note: Optional[str]
    updated_at: str


class DailySeriesPoint(BaseModel):
    date: str
    value: float
    logged: bool
    rolling_7d: float
    rolling_30d: float


class WeekdayStat(BaseModel):
    weekday: int  # 0=Mon .. 6=Sun
    label: str
    adherence_rate: float
    mean_value: float
    sample_count: int


class HeatmapCell(BaseModel):
    date: str
    value: float
    intensity: float  # 0.0 to 1.0
    note: Optional[str] = None


class SummaryStats(BaseModel):
    total_days: int
    logged_days: int
    active_days: int
    adherence_rate: float
    rolling_7d_rate: float
    rolling_30d_rate: float
    rolling_90d_rate: float
    trend_per_week: float
    current_streak: int = 0
    longest_streak: int = 0
    goal_hit_rate: Optional[float] = None
    min_value: Optional[float]
    median_value: Optional[float]
    mean_value: Optional[float]
    p90_value: Optional[float]
    max_value: Optional[float]
    total_value: float


class HabitAnalyticsOut(BaseModel):
    habit: HabitOut
    window: str
    start_date: str
    end_date: str
    stats: SummaryStats
    series: list[DailySeriesPoint]
    weekday_breakdown: list[WeekdayStat]
    heatmap: list[HeatmapCell]


class OverviewHabitRow(BaseModel):
    habit: HabitOut
    rolling_7d_rate: float
    rolling_30d_rate: float
    rolling_90d_rate: float
    trend_per_week: float
    total_logged_days: int
    total_volume_30d: float
    sparkline_30d: list[float]
    current_streak: int = 0
    longest_streak: int = 0
    goal_hit_rate: Optional[float] = None


class OverviewOut(BaseModel):
    as_of: str
    habits: list[OverviewHabitRow]


class CorrelationPair(BaseModel):
    habit_a_id: str
    habit_a_name: str
    habit_b_id: str
    habit_b_name: str
    pearson_r: Optional[float]
    overlap_days: int


class CorrelationsOut(BaseModel):
    window: str
    start_date: str
    end_date: str
    pairs: list[CorrelationPair]


class ImportPayload(BaseModel):
    habits: list[dict]
    entries: list[dict]


class NotificationSettings(BaseModel):
    enabled: bool = True
    missing_daily_enabled: bool = True
    missing_daily_after_hour: int = Field(default=18, ge=0, le=23)
    missing_daily_template: str = "Missing daily log for {date}: {count} habit(s) waiting ({habits})."
    trend_warning_enabled: bool = True
    inactivity_days_threshold: int = Field(default=3, ge=1, le=90)
    trend_warning_template: str = "Be careful to not lose your habit, it has been {days} days since you last {habit}."
    desktop_notify_enabled: bool = True
    check_interval_minutes: int = Field(default=60, ge=5, le=1440)
    run_in_background: bool = True
    start_on_boot: bool = False
    break_reminder_enabled: bool = True
    break_after_minutes: int = Field(default=50, ge=5, le=480)
    break_reminder_template: str = "You have been on screen for {time}. Consider taking a short break."
    theme: Literal["dark", "light"] = "dark"


class NotificationItem(BaseModel):
    kind: Literal["missing_daily", "trend_warning"]
    title: str
    message: str
    habit_id: Optional[str] = None
    days_since_last: Optional[int] = None


TimerMode = Literal["stopwatch", "countdown"]


class TimerSessionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    tag: Optional[str] = Field(default=None, max_length=60)
    habit_id: Optional[str] = None
    mode: TimerMode = "stopwatch"
    duration_seconds: int = Field(ge=1)
    target_seconds: Optional[int] = Field(default=None, ge=1)
    started_at: str
    ended_at: str
    note: Optional[str] = Field(default=None, max_length=500)


class TimerSessionOut(BaseModel):
    id: str
    name: str
    tag: Optional[str]
    habit_id: Optional[str]
    mode: TimerMode
    duration_seconds: int
    target_seconds: Optional[int]
    started_at: str
    ended_at: str
    note: Optional[str]


