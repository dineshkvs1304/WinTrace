from datetime import timedelta

from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.scenarios import make_scenario


def test_normal_system() -> None:
    report = DiagnosticEngine().analyze(make_scenario())

    assert report.sufficient_system_data
    assert not report.findings
    assert report.overall_severity == "information"


def test_cpu_warning() -> None:
    report = DiagnosticEngine().analyze(make_scenario(cpu=90))

    assert report.warning_count == 1
    assert report.overall_severity == "warning"


def test_critical_cpu() -> None:
    report = DiagnosticEngine().analyze(make_scenario(cpu=99))

    assert report.critical_count == 1
    assert report.overall_severity == "critical"


def test_multiple_findings() -> None:
    report = DiagnosticEngine().analyze(
        make_scenario(
            cpu=99,
            memory=99,
            disk=99,
            disk_io_mib=100,
        )
    )

    assert len(report.findings) == 4
    assert report.critical_count == 3
    assert report.information_count == 1


def test_insufficient_samples() -> None:
    report = DiagnosticEngine().analyze(make_scenario(cpu=99, samples=2))

    assert not report.sufficient_system_data
    assert not report.findings


def test_empty_input() -> None:
    report = DiagnosticEngine().analyze([])

    assert report.system_samples == 0
    assert not report.sufficient_system_data


def test_insufficient_duration() -> None:
    report = DiagnosticEngine().analyze(
        make_scenario(
            cpu=99,
            samples=5,
            interval=0.5,
        )
    )

    assert not report.sufficient_system_data


def test_large_sample_gap() -> None:
    samples = make_scenario(cpu=99)

    samples[-1].timestamp += timedelta(minutes=1)

    report = DiagnosticEngine().analyze(samples)

    assert not report.sufficient_system_data


def test_duplicate_timestamps() -> None:
    samples = make_scenario()

    report = DiagnosticEngine().analyze(samples + samples)

    assert report.system_samples == 10

    assert any("Duplicate" in warning for warning in report.warnings)


def test_unsorted_samples() -> None:
    samples = make_scenario(cpu=99)

    report = DiagnosticEngine().analyze(list(reversed(samples)))

    assert report.sufficient_system_data
    assert report.window_start == samples[0].timestamp
    assert report.window_end == samples[-1].timestamp


def test_severity_order() -> None:
    report = DiagnosticEngine().analyze(
        make_scenario(
            cpu=90,
            memory=99,
            disk_io_mib=100,
        )
    )

    assert report.findings[0].severity == "critical"
    assert report.findings[-1].severity == "information"


def test_analysis_duration() -> None:
    report = DiagnosticEngine().analyze(make_scenario())

    assert report.analysis_duration_ms >= 0
