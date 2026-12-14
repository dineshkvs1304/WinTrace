import time

from wintrace.analytics.config import AnalyticsConfig
from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.models import AnalyticsReport
from wintrace.analytics.series import extract_metric_series
from wintrace.collectors.system import SystemCollector


def test_live_metric_extraction() -> None:
    collector = SystemCollector()

    collector.collect()

    time.sleep(0.5)

    snapshot = collector.collect()

    metrics = extract_metric_series([snapshot])

    assert len(metrics) == 6

    cpu = next(metric for metric in metrics if metric.name == "cpu_utilization")

    assert len(cpu.points) == 1
    assert 0 <= cpu.points[0].value <= 100


def test_live_statistical_pipeline() -> None:
    collector = SystemCollector()

    collector.collect()

    baseline = []

    for _ in range(5):
        time.sleep(0.5)
        baseline.append(collector.collect())

    observations = []

    for _ in range(5):
        time.sleep(0.5)
        observations.append(collector.collect())

    engine = AnalyticsEngine(
        AnalyticsConfig(
            minimum_baseline_samples=5,
            rolling_window=3,
        )
    )

    report = engine.analyze(
        baseline,
        observations,
    )

    assert report.metrics_examined == 6
    assert report.metrics_with_baselines >= 4
    assert report.analysis_duration_ms >= 0


def test_live_report_roundtrip() -> None:
    collector = SystemCollector()

    snapshot = collector.collect()

    report = AnalyticsEngine().analyze(
        [snapshot],
        [],
    )

    restored = AnalyticsReport.model_validate_json(report.model_dump_json())

    assert restored == report
