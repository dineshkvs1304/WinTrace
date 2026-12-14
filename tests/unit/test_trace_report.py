import json
from pathlib import Path

from wintrace.reports.trace_report import export_trace_report
from wintrace.tracing.analyzer import TraceAnalyzer


def test_trace_report_export(tmp_path: Path) -> None:
    trace = tmp_path / "trace.csv"

    trace.write_text(
        "Provider,EventType\nKernel,Sample\n",
        encoding="utf-8",
    )

    analysis = TraceAnalyzer().analyze(trace)

    path = export_trace_report(
        analysis,
        tmp_path / "reports" / "trace.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["analysis"]["total_events"] == 1
    assert payload["experiment"] is None


def test_report_event_frequency(tmp_path: Path) -> None:
    trace = tmp_path / "trace.csv"

    trace.write_text(
        "Provider,EventType\nKernel,Sample\nKernel,Sample\n",
        encoding="utf-8",
    )

    path = export_trace_report(
        TraceAnalyzer().analyze(trace),
        tmp_path / "report.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["analysis"]["provider_counts"][0]["count"] == 2
