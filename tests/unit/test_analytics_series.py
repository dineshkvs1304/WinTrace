from datetime import UTC, datetime

import pytest

from wintrace.analytics.models import MetricPoint
from wintrace.analytics.rolling import calculate_rolling_statistics
from wintrace.analytics.scenarios import make_metric_series
from wintrace.analytics.series import (
    extract_metric_series,
    normalize_points,
)
from wintrace.diagnostics.scenarios import make_scenario


def test_normalization_order() -> None:
    series = make_metric_series([1, 2, 3])

    result = normalize_points(list(reversed(series.points)))

    assert [point.value for point in result] == [1, 2, 3]


def test_duplicate_timestamps() -> None:
    series = make_metric_series([1, 2, 3])

    result = normalize_points(series.points + series.points)

    assert len(result) == 3


def test_invalid_values_removed() -> None:
    series = make_metric_series(
        [
            1,
            float("nan"),
            2,
        ]
    )

    assert len(normalize_points(series.points)) == 2


def test_naive_timestamp_rejected() -> None:
    point = MetricPoint(
        timestamp=datetime(2026, 1, 1),
        value=10,
    )

    with pytest.raises(ValueError):
        normalize_points([point])


def test_empty_points() -> None:
    assert normalize_points([]) == []


def test_rolling_mean() -> None:
    series = make_metric_series([1, 2, 3, 4, 5])

    results = calculate_rolling_statistics(
        series.points,
        window=3,
    )

    assert len(results) == 3

    assert [result.mean for result in results] == [2, 3, 4]


def test_rolling_constant_values() -> None:
    series = make_metric_series([10] * 5)

    results = calculate_rolling_statistics(
        series.points,
        window=3,
    )

    assert all(result.standard_deviation == 0 for result in results)


def test_rolling_insufficient_data() -> None:
    series = make_metric_series([1, 2])

    assert not calculate_rolling_statistics(
        series.points,
        window=5,
    )


def test_invalid_rolling_window() -> None:
    with pytest.raises(ValueError):
        calculate_rolling_statistics([], window=1)


def test_extract_telemetry_metrics() -> None:
    samples = make_scenario(
        cpu=30,
        memory=50,
        samples=10,
    )

    metrics = {series.name: series for series in extract_metric_series(samples)}

    assert len(metrics) == 6
    assert len(metrics["cpu_utilization"].points) == 10
    assert metrics["cpu_utilization"].points[0].value == 30
    assert metrics["memory_utilization"].points[0].value == 50


def test_missing_network_metrics() -> None:
    samples = make_scenario()

    for sample in samples:
        sample.network = None

    metrics = {series.name: series for series in extract_metric_series(samples)}

    assert metrics["network_throughput"].points == []


def test_timezone_normalization() -> None:
    point = MetricPoint(
        timestamp=datetime.now(UTC),
        value=5,
    )

    result = normalize_points([point])

    assert result[0].timestamp == point.timestamp
