from datetime import date, timedelta

from app.analytics import compute_correlations, compute_habit_analytics, compute_overview
from app.models import HabitOut


def _habit(tracking_type: str = "binary", reference_target: float | None = None) -> HabitOut:
    return HabitOut(
        id="h1",
        name="Test Habit",
        description=None,
        category="Health",
        tracking_type=tracking_type,  # type: ignore[arg-type]
        unit="min" if tracking_type == "quantitative" else None,
        reference_target=reference_target,
        target_days_per_week=7,
        created_at="2026-01-01T00:00:00+00:00",
        archived_at=None,
    )


def test_binary_rolling_rates_and_missing_days():
    as_of = date(2026, 3, 10)
    # 5 out of last 7 days completed -> 5/7 ~= 0.7143
    entries = [
        ((as_of - timedelta(days=offset)).isoformat(), 1.0)
        for offset in [0, 1, 3, 4, 6]
    ]
    res = compute_habit_analytics(_habit("binary"), entries, window="30d", as_of=as_of)

    assert res.stats.total_days == 30
    assert res.stats.active_days == 5
    assert abs(res.stats.rolling_7d_rate - 5 / 7) < 1e-3
    assert abs(res.stats.rolling_30d_rate - 5 / 30) < 1e-3
    assert res.stats.total_value == 5.0
    assert len(res.series) == 30
    assert len(res.weekday_breakdown) == 7
    assert len(res.heatmap) == 365


def test_quantitative_stats_and_positive_trend():
    as_of = date(2026, 3, 10)
    # Linearly increasing from 10 to 23 over 14 days (+7 per week)
    entries = [
        ((as_of - timedelta(days=13 - i)).isoformat(), float(10 + i))
        for i in range(14)
    ]
    res = compute_habit_analytics(
        _habit("quantitative", reference_target=20.0),
        entries,
        window="30d",
        as_of=as_of,
    )

    assert res.stats.active_days == 14
    assert res.stats.min_value == 10.0
    assert res.stats.max_value == 23.0
    assert res.stats.median_value == 16.5
    assert res.stats.total_value == sum(10 + i for i in range(14))
    assert res.stats.trend_per_week > 0
    assert res.stats.p90_value is not None and res.stats.p90_value > 20.0


def test_overview_summary():
    as_of = date(2026, 3, 10)
    h1 = _habit("binary")
    h2 = _habit("quantitative", reference_target=30.0).model_copy(update={"id": "h2", "name": "Reading"})
    entries = {
        "h1": [(as_of.isoformat(), 1.0)],
        "h2": [(as_of.isoformat(), 45.0), ((as_of - timedelta(days=1)).isoformat(), 30.0)],
    }
    ov = compute_overview([h1, h2], entries, as_of=as_of)
    assert len(ov.habits) == 2
    assert ov.habits[0].total_logged_days == 1
    assert ov.habits[1].total_volume_30d == 75.0
    assert len(ov.habits[1].sparkline_30d) == 30


def test_pairwise_correlations():
    as_of = date(2026, 3, 10)
    h1 = _habit("binary")
    h2 = _habit("quantitative").model_copy(update={"id": "h2", "name": "Reading"})
    entries = {
        "h1": [((as_of - timedelta(days=i)).isoformat(), 1.0 if i % 2 == 0 else 0.0) for i in range(10)],
        "h2": [((as_of - timedelta(days=i)).isoformat(), 30.0 if i % 2 == 0 else 10.0) for i in range(10)],
    }
    corr = compute_correlations([h1, h2], entries, window="30d", as_of=as_of)
    assert len(corr.pairs) == 1
    assert corr.pairs[0].pearson_r is not None
    assert corr.pairs[0].pearson_r > 0.9

