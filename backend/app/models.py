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


class SummaryStats(BaseModel):
    total_days: int
    logged_days: int
    active_days: int
    adherence_rate: float
    rolling_7d_rate: float
    rolling_30d_rate: float
    rolling_90d_rate: float
    trend_per_week: float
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

