from __future__ import annotations

from datetime import date, timedelta
import math
import statistics
from typing import Iterable

from .models import (
    CorrelationPair,
    CorrelationsOut,
    DailySeriesPoint,
    HabitAnalyticsOut,
    HabitOut,
    HeatmapCell,
    OverviewHabitRow,
    OverviewOut,
    SummaryStats,
    WeekdayStat,
)

WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

WINDOW_TO_DAYS: dict[str, int | None] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "1y": 365,
    "all": None,
}


def _percentile(sorted_vals: list[float], p: float) -> float:
    """Compute linear-interpolated percentile (p in [0, 1]) on sorted non-empty list."""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * p
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def _linear_slope_per_week(values: list[float]) -> float:
    """Ordinary least squares slope expressed as change per 7 days."""
    n = len(values)
    if n < 2:
        return 0.0
    x_mean = (n - 1) / 2.0
    y_mean = sum(values) / n
    num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(values))
    den = sum((i - x_mean) ** 2 for i in range(n))
    if den == 0:
        return 0.0
    return (num / den) * 7.0


def _rolling_window_mean(values: list[float], idx: int, window: int) -> float:
    start = max(0, idx - window + 1)
    chunk = values[start : idx + 1]
    return sum(chunk) / len(chunk)


def _parse_date(d: str) -> date:
    return date.fromisoformat(d[:10])


def _window_start(
    habit: HabitOut,
    entry_map: dict[date, float],
    window: str,
    as_of: date,
) -> date:
    days = WINDOW_TO_DAYS.get(window, 30)
    if days is not None:
        return as_of - timedelta(days=days - 1)
    candidates = [_parse_date(habit.created_at)]
    if entry_map:
        candidates.append(min(entry_map.keys()))
    return min(min(candidates), as_of)


def _adherence_value(habit: HabitOut, raw_val: float) -> float:
    return 1.0 if raw_val > 0 else 0.0


def _rolling_adherence_at_end(
    habit: HabitOut,
    entry_map: dict[date, float],
    as_of: date,
    days: int,
) -> float:
    start = as_of - timedelta(days=days - 1)
    hits = 0.0
    for i in range(days):
        d = start + timedelta(days=i)
        hits += _adherence_value(habit, entry_map.get(d, 0.0))
    return hits / days


def _is_mandatory_day(d: date, target_days_per_week: int) -> bool:
    """Return True if weekday falls within the user's mandatory schedule.

    The first ``target_days_per_week`` weekdays (Mon=0 … Sun=6) are
    considered mandatory.  e.g. target=5 → Mon–Fri mandatory.
    """
    return d.weekday() < target_days_per_week


def compute_streak(
    entry_map: dict[date, float],
    as_of: date,
    target_days_per_week: int = 7,
) -> tuple[int, int]:
    """Return (current_streak, longest_streak) counting only mandatory weekdays.

    A *mandatory day* is any weekday whose index (Mon=0) is less than
    ``target_days_per_week``.  Missing a non-mandatory day does not break
    the streak.  Streak values count the number of consecutive mandatory
    days that were completed (value > 0).
    """
    if not entry_map and target_days_per_week == 0:
        return 0, 0

    # Determine the full history range to scan
    if entry_map:
        earliest = min(entry_map.keys())
    else:
        earliest = as_of

    # Build ordered list of mandatory days from earliest to as_of
    mandatory: list[date] = []
    cur = earliest
    while cur <= as_of:
        if _is_mandatory_day(cur, target_days_per_week):
            mandatory.append(cur)
        cur += timedelta(days=1)

    if not mandatory:
        return 0, 0

    # Walk the mandatory list to compute streaks
    longest = 0
    running = 0
    for d in mandatory:
        if entry_map.get(d, 0.0) > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    # Current streak = streak ending at the last mandatory day on or before as_of
    current = 0
    for d in reversed(mandatory):
        if entry_map.get(d, 0.0) > 0:
            current += 1
        else:
            break

    return current, longest


def compute_habit_analytics(
    habit: HabitOut,
    entries: Iterable[tuple[str, float]],
    window: str = "30d",
    as_of: date | None = None,
    notes_by_date: dict[str, str] | None = None,
) -> HabitAnalyticsOut:
    """Compute rolling rates, trend slope, weekday distribution, and heatmap."""
    today = as_of or date.today()
    entry_map: dict[date, float] = {}
    for d_str, val in entries:
        entry_map[_parse_date(d_str)] = float(val)

    start = _window_start(habit, entry_map, window, today)
    if start > today:
        start = today

    total_days = (today - start).days + 1
    dates = [start + timedelta(days=i) for i in range(total_days)]

    # Build history buffer (up to 29 extra days before `start`) so rolling_30d at `start` is accurate
    pad_days = 29
    padded_start = start - timedelta(days=pad_days)
    padded_dates = [padded_start + timedelta(days=i) for i in range(pad_days + total_days)]
    padded_vals = [entry_map.get(d, 0.0) for d in padded_dates]

    series: list[DailySeriesPoint] = []
    window_vals: list[float] = []
    active_vals: list[float] = []
    logged_days = 0
    active_days = 0

    for idx_in_win, d in enumerate(dates):
        pad_idx = idx_in_win + pad_days
        raw_val = padded_vals[pad_idx]
        is_logged = d in entry_map
        if is_logged:
            logged_days += 1
        if raw_val > 0:
            active_days += 1
            active_vals.append(raw_val)
        window_vals.append(raw_val)

        series.append(
            DailySeriesPoint(
                date=d.isoformat(),
                value=round(raw_val, 4),
                logged=is_logged,
                rolling_7d=round(_rolling_window_mean(padded_vals, pad_idx, 7), 4),
                rolling_30d=round(_rolling_window_mean(padded_vals, pad_idx, 30), 4),
            )
        )

    # Weekday breakdown
    weekday_buckets: list[list[float]] = [[] for _ in range(7)]
    for d, val in zip(dates, window_vals):
        weekday_buckets[d.weekday()].append(val)

    weekday_breakdown: list[WeekdayStat] = []
    for wd in range(7):
        bucket = weekday_buckets[wd]
        if bucket:
            adh = sum(1.0 for v in bucket if v > 0) / len(bucket)
            mean_v = sum(bucket) / len(bucket)
        else:
            adh = 0.0
            mean_v = 0.0
        weekday_breakdown.append(
            WeekdayStat(
                weekday=wd,
                label=WEEKDAY_LABELS[wd],
                adherence_rate=round(adh, 4),
                mean_value=round(mean_v, 4),
                sample_count=len(bucket),
            )
        )

    # Heatmap (always up to 365 days ending at `today` for yearly context)
    hm_days = max(total_days, 365) if window != "all" else total_days
    hm_start = today - timedelta(days=hm_days - 1)
    hm_dates = [hm_start + timedelta(days=i) for i in range(hm_days)]
    hm_raw = [entry_map.get(d, 0.0) for d in hm_dates]
    positive_hm = sorted(v for v in hm_raw if v > 0)
    if habit.tracking_type == "binary":
        norm_cap = 1.0
    elif habit.reference_target and habit.reference_target > 0:
        norm_cap = habit.reference_target
    elif positive_hm:
        norm_cap = max(_percentile(positive_hm, 0.9), 1e-9)
    else:
        norm_cap = 1.0

    heatmap = [
        HeatmapCell(
            date=d.isoformat(),
            value=round(v, 4),
            intensity=round(min(1.0, max(0.0, v / norm_cap)), 4) if v > 0 else 0.0,
            note=notes_by_date.get(d.isoformat()) if notes_by_date else None,
        )
        for d, v in zip(hm_dates, hm_raw)
    ]

    # Summary statistics
    current_streak, longest_streak = compute_streak(entry_map, today, habit.target_days_per_week)
    goal_hit_rate: float | None = None
    if habit.daily_goal and habit.daily_goal > 0:
        goal_hits = sum(1 for v in window_vals if v >= habit.daily_goal)
        goal_hit_rate = round(goal_hits / total_days, 4) if total_days else 0.0
    sorted_active = sorted(active_vals)
    stats = SummaryStats(
        total_days=total_days,
        logged_days=logged_days,
        active_days=active_days,
        adherence_rate=round(active_days / total_days, 4) if total_days else 0.0,
        rolling_7d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 7), 4),
        rolling_30d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 30), 4),
        rolling_90d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 90), 4),
        trend_per_week=round(_linear_slope_per_week(window_vals), 4),
        current_streak=current_streak,
        longest_streak=longest_streak,
        goal_hit_rate=goal_hit_rate,
        min_value=round(sorted_active[0], 4) if sorted_active else None,
        median_value=round(statistics.median(sorted_active), 4) if sorted_active else None,
        mean_value=round(sum(sorted_active) / len(sorted_active), 4) if sorted_active else None,
        p90_value=round(_percentile(sorted_active, 0.9), 4) if sorted_active else None,
        max_value=round(sorted_active[-1], 4) if sorted_active else None,
        total_value=round(sum(window_vals), 4),
    )

    return HabitAnalyticsOut(
        habit=habit,
        window=window,
        start_date=start.isoformat(),
        end_date=today.isoformat(),
        stats=stats,
        series=series,
        weekday_breakdown=weekday_breakdown,
        heatmap=heatmap,
    )


def compute_overview(
    habits: list[HabitOut],
    entries_by_habit: dict[str, list[tuple[str, float]]],
    as_of: date | None = None,
) -> OverviewOut:
    """Compute overview summary rows for all active habits."""
    today = as_of or date.today()
    rows: list[OverviewHabitRow] = []

    for habit in habits:
        raw_entries = entries_by_habit.get(habit.id, [])
        entry_map = {_parse_date(d): float(v) for d, v in raw_entries}

        start_30 = today - timedelta(days=29)
        spark_30 = [round(entry_map.get(start_30 + timedelta(days=i), 0.0), 4) for i in range(30)]
        current_streak, longest_streak = compute_streak(entry_map, today, habit.target_days_per_week)

        rows.append(
            OverviewHabitRow(
                habit=habit,
                rolling_7d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 7), 4),
                rolling_30d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 30), 4),
                rolling_90d_rate=round(_rolling_adherence_at_end(habit, entry_map, today, 90), 4),
                trend_per_week=round(_linear_slope_per_week(spark_30), 4),
                current_streak=current_streak,
                longest_streak=longest_streak,
                total_logged_days=sum(1 for v in entry_map.values() if v > 0),
                total_volume_30d=round(sum(spark_30), 4),
                sparkline_30d=spark_30,
            )
        )

    return OverviewOut(as_of=today.isoformat(), habits=rows)


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x == 0 or den_y == 0:
        return None
    return max(-1.0, min(1.0, num / (den_x * den_y)))


def compute_correlations(
    habits: list[HabitOut],
    entries_by_habit: dict[str, list[tuple[str, float]]],
    window: str = "90d",
    as_of: date | None = None,
) -> CorrelationsOut:
    """Compute pairwise Pearson correlation across active habits over the window."""
    today = as_of or date.today()
    days = WINDOW_TO_DAYS.get(window, 90) or 90
    start = today - timedelta(days=days - 1)
    dates = [start + timedelta(days=i) for i in range(days)]

    maps: dict[str, dict[date, float]] = {}
    for h in habits:
        maps[h.id] = {_parse_date(d): float(v) for d, v in entries_by_habit.get(h.id, [])}

    pairs: list[CorrelationPair] = []
    for i in range(len(habits)):
        for j in range(i + 1, len(habits)):
            ha, hb = habits[i], habits[j]
            xs = [maps[ha.id].get(d, 0.0) for d in dates]
            ys = [maps[hb.id].get(d, 0.0) for d in dates]
            r = _pearson(xs, ys)
            pairs.append(
                CorrelationPair(
                    habit_a_id=ha.id,
                    habit_a_name=ha.name,
                    habit_b_id=hb.id,
                    habit_b_name=hb.name,
                    pearson_r=round(r, 4) if r is not None else None,
                    overlap_days=len(dates),
                )
            )

    pairs.sort(key=lambda p: abs(p.pearson_r or 0.0), reverse=True)
    return CorrelationsOut(
        window=window,
        start_date=start.isoformat(),
        end_date=today.isoformat(),
        pairs=pairs,
    )

