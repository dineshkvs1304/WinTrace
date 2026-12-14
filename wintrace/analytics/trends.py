import statistics

from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.models import (
    MetricPoint,
    TrendDirection,
    TrendResult,
)
from wintrace.analytics.series import normalize_points


def analyze_trend(
    points: list[MetricPoint],
    config: AnalyticsConfig,
) -> TrendResult:
    ordered = normalize_points(points)

    count = len(ordered)

    if count < config.minimum_trend_samples:
        return TrendResult(
            direction="insufficient_data",
            sample_count=count,
        )

    start = ordered[0].timestamp

    x = [(point.timestamp - start).total_seconds() for point in ordered]

    y = [point.value for point in ordered]

    mean_x = statistics.mean(x)
    mean_y = statistics.mean(y)

    variance_x = sum((value - mean_x) ** 2 for value in x)

    if variance_x <= 0:
        return TrendResult(
            direction="insufficient_data",
            sample_count=count,
        )

    covariance = sum((left - mean_x) * (right - mean_y) for left, right in zip(x, y, strict=True))

    slope = covariance / variance_x

    intercept = mean_y - slope * mean_x

    predictions = [intercept + slope * value for value in x]

    residual = sum(
        (actual - predicted) ** 2 for actual, predicted in zip(y, predictions, strict=True)
    )

    total = sum((value - mean_y) ** 2 for value in y)

    r_squared = max(0.0, min(1.0, 1 - residual / total)) if total > 0 else 1.0

    change = slope * x[-1]

    reference = max(abs(mean_y), 1e-9)

    direction: TrendDirection = "stable"

    if (
        r_squared >= config.minimum_trend_r_squared
        and abs(change) / reference >= config.trend_change_fraction
    ):
        direction = "increasing" if change > 0 else "decreasing"

    return TrendResult(
        direction=direction,
        sample_count=count,
        slope_per_second=slope,
        estimated_change=change,
        r_squared=r_squared,
    )
