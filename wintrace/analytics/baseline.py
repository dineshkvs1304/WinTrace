from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.models import BaselineProfile, MetricSeries
from wintrace.analytics.series import normalize_points
from wintrace.analytics.statistics import summarize

MAD_SCALE = 0.6744897501960817


def build_baseline(
    series: MetricSeries,
    config: AnalyticsConfig,
) -> BaselineProfile | None:
    points = normalize_points(series.points)

    if len(points) < config.minimum_baseline_samples:
        return None

    summary = summarize([point.value for point in points])

    if summary is None:
        return None

    standard_range = config.z_score_threshold * summary.standard_deviation

    robust_range = config.modified_z_score_threshold * summary.median_absolute_deviation / MAD_SCALE

    iqr_range = config.iqr_multiplier * summary.interquartile_range

    return BaselineProfile(
        metric=series.name,
        unit=series.unit,
        window_start=points[0].timestamp,
        window_end=points[-1].timestamp,
        statistics=summary,
        z_lower=summary.mean - standard_range,
        z_upper=summary.mean + standard_range,
        modified_z_lower=summary.median - robust_range,
        modified_z_upper=summary.median + robust_range,
        iqr_lower=summary.p25 - iqr_range,
        iqr_upper=summary.p75 + iqr_range,
    )
