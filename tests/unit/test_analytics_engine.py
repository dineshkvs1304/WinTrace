from datetime import timedelta

import pytest

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.scenarios import (
    make_baseline_and_observations,
)
from wintrace.diagnostics.scenarios import make_scenario


def test_normal_metric_analysis() -> None:
    baseline, observations = make_baseline_and_observations([20] * 10)

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert result.baseline is not None
    assert not result.anomalies
    assert result.observations_examined == 10


def test_multiple_anomalies() -> None:
    baseline, observations = make_baseline_and_observations([80, 20, 90, 20, 75])

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert len(result.anomalies) == 3


def test_metric_mismatch() -> None:
    baseline, observations = make_baseline_and_observations([20])

    observations.name = "memory_utilization"

    with pytest.raises(ValueError):
        AnalyticsEngine().analyze_metric(
            baseline,
            observations,
        )


def test_unit_mismatch() -> None:
    baseline, observations = make_baseline_and_observations([20])

    observations.unit = "MiB"

    with pytest.raises(ValueError):
        AnalyticsEngine().analyze_metric(
            baseline,
            observations,
        )


def test_insufficient_baseline() -> None:
    baseline, observations = make_baseline_and_observations(
        [90],
        baseline_values=[20] * 5,
    )

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert result.baseline is None
    assert not result.anomalies
    assert result.warnings


def test_overlap_removed() -> None:
    baseline, observations = make_baseline_and_observations([90])

    observations.points.extend(baseline.points[:3])

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert result.observations_examined == 1
    assert len(result.anomalies) == 1


def test_empty_observations() -> None:
    baseline, observations = make_baseline_and_observations([])

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert result.observations_examined == 0
    assert result.observation_statistics is None


def test_zero_dispersion_warning() -> None:
    baseline, observations = make_baseline_and_observations(
        [80],
        baseline_values=[20] * 30,
    )

    result = AnalyticsEngine().analyze_metric(
        baseline,
        observations,
    )

    assert any("Zero baseline dispersion" in warning for warning in result.warnings)


def test_complete_telemetry_analysis() -> None:
    baseline = make_scenario(
        cpu=20,
        samples=30,
    )

    for index, sample in enumerate(baseline):
        sample.cpu.utilization_percent = 18 + index % 5

    observations = make_scenario(
        cpu=90,
        samples=10,
    )

    start = baseline[-1].timestamp + timedelta(seconds=2)

    for index, sample in enumerate(observations):
        sample.timestamp = start + timedelta(seconds=index * 2)

    report = AnalyticsEngine().analyze(
        baseline,
        observations,
    )

    assert report.metrics_examined == 6
    assert report.metrics_with_baselines == 5
    assert report.total_anomalies == 10


def test_empty_telemetry() -> None:
    report = AnalyticsEngine().analyze([], [])

    assert report.metrics_with_baselines == 0
    assert report.total_anomalies == 0
    assert report.warnings
