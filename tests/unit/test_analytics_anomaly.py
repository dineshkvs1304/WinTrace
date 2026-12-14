import pytest

from wintrace.analytics.anomaly import (
    calculate_modified_z_score,
    calculate_z_score,
    detect_anomaly,
)
from wintrace.analytics.baseline import build_baseline
from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.scenarios import (
    make_baseline_and_observations,
)


def test_z_score() -> None:
    assert calculate_z_score(30, 20, 5) == 2


def test_negative_z_score() -> None:
    assert calculate_z_score(10, 20, 5) == -2


def test_zero_standard_deviation() -> None:
    assert calculate_z_score(30, 20, 0) is None


def test_modified_z_score() -> None:
    assert calculate_modified_z_score(30, 20, 2) == pytest.approx(3.37244875)


def test_zero_mad() -> None:
    assert calculate_modified_z_score(30, 20, 0) is None


@pytest.mark.parametrize(
    ("value", "direction"),
    [
        (80, "high"),
        (0, "low"),
        (60, "high"),
        (5, "low"),
    ],
)
def test_anomaly_detection(
    value: float,
    direction: str,
) -> None:
    config = AnalyticsConfig()

    baseline_series, observations = make_baseline_and_observations([value])

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    result = detect_anomaly(
        observations.points[0],
        baseline,
        config,
    )

    assert result is not None
    assert result.direction == direction
    assert result.agreement_count == 3


@pytest.mark.parametrize("value", [18, 19, 20, 21, 22])
def test_normal_observation(value: float) -> None:
    config = AnalyticsConfig()

    baseline_series, observations = make_baseline_and_observations([value])

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    assert (
        detect_anomaly(
            observations.points[0],
            baseline,
            config,
        )
        is None
    )


def test_constant_baseline_consensus() -> None:
    config = AnalyticsConfig()

    baseline_series, observations = make_baseline_and_observations(
        [80],
        baseline_values=[20] * 30,
    )

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    assert (
        detect_anomaly(
            observations.points[0],
            baseline,
            config,
        )
        is None
    )


def test_single_method_detection() -> None:
    config = AnalyticsConfig(minimum_method_agreement=1)

    baseline_series, observations = make_baseline_and_observations(
        [80],
        baseline_values=[20] * 30,
    )

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    result = detect_anomaly(
        observations.points[0],
        baseline,
        config,
    )

    assert result is not None
    assert result.methods == ["iqr"]


def test_baseline_overlap() -> None:
    config = AnalyticsConfig()

    baseline_series, observations = make_baseline_and_observations([80])

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    point = observations.points[0]

    point.timestamp = baseline.window_end

    assert (
        detect_anomaly(
            point,
            baseline,
            config,
        )
        is None
    )


def test_relative_change_guard() -> None:
    config = AnalyticsConfig(minimum_relative_change=0.5)

    baseline_series, observations = make_baseline_and_observations([28])

    baseline = build_baseline(
        baseline_series,
        config,
    )

    assert baseline is not None

    assert (
        detect_anomaly(
            observations.points[0],
            baseline,
            config,
        )
        is None
    )
