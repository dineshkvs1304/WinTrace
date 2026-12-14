from pathlib import Path

from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.models import DiagnosticReport
from wintrace.diagnostics.scenarios import make_scenario
from wintrace.reports.diagnostic_report import (
    export_diagnostic_report,
    format_diagnostic_report,
)


def test_report_export(tmp_path: Path) -> None:
    report = DiagnosticEngine().analyze(make_scenario(cpu=99))

    path = export_diagnostic_report(
        report,
        tmp_path / "reports" / "diagnostic.json",
    )

    restored = DiagnosticReport.model_validate_json(path.read_text(encoding="utf-8"))

    assert restored == report


def test_report_format() -> None:
    report = DiagnosticEngine().analyze(make_scenario(cpu=99))

    output = format_diagnostic_report(report)

    assert "CPU_SATURATION" in output
    assert "CRITICAL" in output
    assert "Evidence:" in output


def test_normal_report_format() -> None:
    report = DiagnosticEngine().analyze(make_scenario())

    output = format_diagnostic_report(report)

    assert "No configured diagnostic rules" in output
