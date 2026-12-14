import pytest

from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.scenarios import make_metric_series
from wintrace.analytics.trends import analyze_trend


def test_increasing_trend() -> None:
    series = make_metric_series([10, 20, 30, 40, 50])

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "increasing"
    assert result.slope_per_second == pytest.approx(5)
    assert result.r_squared == pytest.approx(1)


def test_decreasing_trend() -> None:
    series = make_metric_series([50, 40, 30, 20, 10])

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "decreasing"


def test_constant_trend() -> None:
    series = make_metric_series([20] * 10)

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "stable"
    assert result.slope_per_second == 0


def test_oscillating_values() -> None:
    series = make_metric_series([10, 30, 10, 30, 10, 30, 10])

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "stable"


def test_insufficient_samples() -> None:
    series = make_metric_series([10, 20])

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "insufficient_data"


def test_empty_trend() -> None:
    result = analyze_trend(
        [],
        AnalyticsConfig(),
    )

    assert result.sample_count == 0
    assert result.direction == "insufficient_data"


def test_small_change() -> None:
    series = make_metric_series([100, 101, 102, 103, 104])

    result = analyze_trend(
        series.points,
        AnalyticsConfig(),
    )

    assert result.direction == "stable"


def test_unsorted_trend() -> None:
    series = make_metric_series([10, 20, 30, 40, 50])

    result = analyze_trend(
        list(reversed(series.points)),
        AnalyticsConfig(),
    )

    assert result.direction == "increasing"
