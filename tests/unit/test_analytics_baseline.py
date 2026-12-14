import pytest
from pydantic import ValidationError

from wintrace.analytics.baseline import build_baseline
from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.scenarios import make_metric_series


def test_valid_baseline() -> None:
    series = make_metric_series([18, 19, 20, 21, 22] * 6)

    baseline = build_baseline(
        series,
        AnalyticsConfig(),
    )

    assert baseline is not None
    assert baseline.statistics.sample_count == 30
    assert baseline.statistics.mean == 20
    assert baseline.z_lower < 20
    assert baseline.z_upper > 20
    assert baseline.iqr_lower == 16
    assert baseline.iqr_upper == 24


def test_insufficient_baseline() -> None:
    series = make_metric_series([10] * 5)

    assert (
        build_baseline(
            series,
            AnalyticsConfig(),
        )
        is None
    )


def test_constant_baseline() -> None:
    baseline = build_baseline(
        make_metric_series([20] * 30),
        AnalyticsConfig(),
    )

    assert baseline is not None
    assert baseline.z_lower == 20
    assert baseline.z_upper == 20
    assert baseline.modified_z_upper == 20


def test_duplicate_baseline_samples() -> None:
    series = make_metric_series([10] * 10)

    series.points = series.points + series.points

    assert (
        build_baseline(
            series,
            AnalyticsConfig(),
        )
        is None
    )


def test_custom_minimum_baseline() -> None:
    baseline = build_baseline(
        make_metric_series([10] * 5),
        AnalyticsConfig(minimum_baseline_samples=5),
    )

    assert baseline is not None


@pytest.mark.parametrize(
    "updates",
    [
        {"minimum_baseline_samples": 1},
        {"rolling_window": 1},
        {"z_score_threshold": 0},
        {"modified_z_score_threshold": 0},
        {"iqr_multiplier": 0},
        {"minimum_method_agreement": 4},
        {"minimum_relative_change": -1},
        {"minimum_trend_r_squared": 2},
    ],
)
def test_invalid_configuration(
    updates: dict[str, float],
) -> None:
    with pytest.raises(ValidationError):
        AnalyticsConfig.model_validate(updates)
