import time

from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.models import DiagnosticReport


def test_live_diagnostic_pipeline() -> None:
    system = SystemCollector()
    processes = ProcessCollector()

    system.collect()
    processes.collect()

    system_samples = []
    process_samples = []

    for _ in range(5):
        time.sleep(0.5)

        system_samples.append(system.collect())
        process_samples.append(processes.collect())

    config = DiagnosticConfig(
        minimum_duration_seconds=1,
        maximum_sample_gap_seconds=30,
    )

    report = DiagnosticEngine(config).analyze(
        system_samples,
        process_samples,
    )

    assert report.system_samples == 5
    assert report.process_samples == 5
    assert report.sufficient_system_data

    assert report.overall_severity in {
        "information",
        "warning",
        "critical",
    }


def test_live_report_serialization() -> None:
    snapshot = SystemCollector().collect()

    report = DiagnosticEngine().analyze([snapshot])

    restored = DiagnosticReport.model_validate_json(report.model_dump_json())

    assert restored == report


def test_live_single_sample_guard() -> None:
    snapshot = SystemCollector().collect()

    report = DiagnosticEngine().analyze([snapshot])

    assert not report.sufficient_system_data
    assert not report.findings
