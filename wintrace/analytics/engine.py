import time
from datetime import UTC, datetime

from wintrace.analytics.anomaly import detect_anomaly
from wintrace.analytics.baseline import build_baseline
from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.models import (
    AnalyticsReport,
    AnomalyObservation,
    MetricAnalysis,
    MetricSeries,
)
from wintrace.analytics.rolling import calculate_rolling_statistics
from wintrace.analytics.series import (
    extract_metric_series,
    normalize_points,
)
from wintrace.analytics.statistics import summarize
from wintrace.analytics.trends import analyze_trend
from wintrace.collectors.models import TelemetrySnapshot


class AnalyticsEngine:
    def __init__(
        self,
        config: AnalyticsConfig | None = None,
    ) -> None:
        self.config = config or AnalyticsConfig()

    def analyze_metric(
        self,
        baseline_series: MetricSeries,
        observation_series: MetricSeries,
    ) -> MetricAnalysis:
        if baseline_series.name != observation_series.name:
            raise ValueError("Metric names must match")

        if baseline_series.unit != observation_series.unit:
            raise ValueError("Metric units must match")

        warnings: list[str] = []

        baseline = build_baseline(
            baseline_series,
            self.config,
        )

        observations = normalize_points(observation_series.points)

        baseline_points = normalize_points(baseline_series.points)

        if baseline_points:
            cutoff = baseline_points[-1].timestamp

            original_count = len(observations)

            observations = [point for point in observations if point.timestamp > cutoff]

            if len(observations) != original_count:
                warnings.append("Overlapping baseline observations were excluded.")

        anomalies: list[AnomalyObservation] = []

        if baseline is None:
            warnings.append("Insufficient samples to establish a baseline.")

        else:
            summary = baseline.statistics

            if summary.standard_deviation == 0 or summary.median_absolute_deviation == 0:
                warnings.append("Zero baseline dispersion limits anomaly methods.")

            for point in observations:
                anomaly = detect_anomaly(
                    point,
                    baseline,
                    self.config,
                )

                if anomaly is not None:
                    anomalies.append(anomaly)

        if not observations:
            warnings.append("No valid observations available.")

        return MetricAnalysis(
            metric=baseline_series.name,
            unit=baseline_series.unit,
            baseline=baseline,
            observation_statistics=summarize([point.value for point in observations]),
            rolling_statistics=calculate_rolling_statistics(
                observations,
                self.config.rolling_window,
            ),
            trend=analyze_trend(
                observations,
                self.config,
            ),
            observations_examined=len(observations),
            anomalies=anomalies,
            warnings=warnings,
        )

    def analyze(
        self,
        baseline_samples: list[TelemetrySnapshot],
        observation_samples: list[TelemetrySnapshot],
    ) -> AnalyticsReport:
        started = time.perf_counter()

        baseline_series = extract_metric_series(baseline_samples)

        observation_series = {
            series.name: series for series in extract_metric_series(observation_samples)
        }

        analyses = [
            self.analyze_metric(
                series,
                observation_series[series.name],
            )
            for series in baseline_series
        ]

        warnings: list[str] = []

        if not baseline_samples:
            warnings.append("Baseline telemetry is empty.")

        if not observation_samples:
            warnings.append("Observation telemetry is empty.")

        return AnalyticsReport(
            timestamp=datetime.now(UTC),
            analysis_duration_ms=(time.perf_counter() - started) * 1000,
            metrics_examined=len(analyses),
            metrics_with_baselines=sum(analysis.baseline is not None for analysis in analyses),
            total_anomalies=sum(len(analysis.anomalies) for analysis in analyses),
            analyses=analyses,
            warnings=warnings,
        )
