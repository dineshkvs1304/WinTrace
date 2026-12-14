import math

from wintrace.analytics.baseline import MAD_SCALE
from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.models import (
    AnomalyDirection,
    AnomalyObservation,
    BaselineProfile,
    MetricPoint,
)


def calculate_z_score(
    value: float,
    mean: float,
    deviation: float,
) -> float | None:
    if deviation <= 0:
        return None

    return (value - mean) / deviation


def calculate_modified_z_score(
    value: float,
    median: float,
    mad: float,
) -> float | None:
    if mad <= 0:
        return None

    return MAD_SCALE * (value - median) / mad


def detect_anomaly(
    point: MetricPoint,
    baseline: BaselineProfile,
    config: AnalyticsConfig,
) -> AnomalyObservation | None:
    if not math.isfinite(point.value):
        return None

    if point.timestamp <= baseline.window_end:
        return None

    value = point.value
    summary = baseline.statistics

    difference = value - summary.median

    if difference == 0:
        return None

    relative_change: float | None = None

    if summary.median != 0:
        relative_change = abs(difference) / abs(summary.median)

        if relative_change < config.minimum_relative_change:
            return None

    z_score = calculate_z_score(
        value,
        summary.mean,
        summary.standard_deviation,
    )

    modified_score = calculate_modified_z_score(
        value,
        summary.median,
        summary.median_absolute_deviation,
    )

    methods: list[str] = []

    if z_score is not None and abs(z_score) >= config.z_score_threshold:
        methods.append("z_score")

    if modified_score is not None and abs(modified_score) >= config.modified_z_score_threshold:
        methods.append("modified_z_score")

    if value < baseline.iqr_lower or value > baseline.iqr_upper:
        methods.append("iqr")

    if len(methods) < config.minimum_method_agreement:
        return None

    direction: AnomalyDirection = "high" if difference > 0 else "low"

    return AnomalyObservation(
        metric=baseline.metric,
        unit=baseline.unit,
        timestamp=point.timestamp,
        observed_value=value,
        baseline_median=summary.median,
        direction=direction,
        z_score=z_score,
        modified_z_score=modified_score,
        methods=methods,
        agreement_count=len(methods),
        relative_change=relative_change,
    )
