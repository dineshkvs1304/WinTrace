from pathlib import Path

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.models import AnalyticsReport
from wintrace.reports.analytics_report import (
    export_analytics_report,
    format_analytics_report,
)


def test_report_serialization(tmp_path: Path) -> None:
    report = AnalyticsEngine().analyze([], [])

    path = export_analytics_report(
        report,
        tmp_path / "reports" / "analytics.json",
    )

    restored = AnalyticsReport.model_validate_json(path.read_text(encoding="utf-8"))

    assert restored == report


def test_report_format() -> None:
    report = AnalyticsEngine().analyze([], [])

    output = format_analytics_report(report)

    assert "WINTRACE STATISTICAL ANALYSIS" in output
    assert "Metrics examined: 6" in output
    assert "Anomalous observations: 0" in output


def test_report_parent_creation(tmp_path: Path) -> None:
    report = AnalyticsEngine().analyze([], [])

    path = export_analytics_report(
        report,
        tmp_path / "nested" / "reports" / "report.json",
    )

    assert path.exists()
    assert path.stat().st_size > 0
