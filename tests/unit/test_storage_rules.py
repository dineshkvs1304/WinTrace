import pytest

from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.scenarios import make_scenario
from wintrace.diagnostics.storage_rules import (
    detect_disk_activity,
    detect_storage_pressure,
)


@pytest.mark.parametrize(
    ("disk", "severity"),
    [
        (40, None),
        (89, None),
        (90, "warning"),
        (95, "warning"),
        (97, "critical"),
        (100, "critical"),
    ],
)
def test_storage_thresholds(
    disk: float,
    severity: str | None,
) -> None:
    findings = detect_storage_pressure(
        make_scenario(disk=disk),
        DiagnosticConfig(),
    )

    if severity is None:
        assert not findings
    else:
        assert findings[0].severity == severity


def test_elevated_disk_activity() -> None:
    findings = detect_disk_activity(
        make_scenario(disk_io_mib=100),
        DiagnosticConfig(),
    )

    assert len(findings) == 1
    assert findings[0].severity == "information"


def test_normal_disk_activity() -> None:
    assert not detect_disk_activity(
        make_scenario(disk_io_mib=5),
        DiagnosticConfig(),
    )


def test_missing_disk_io() -> None:
    samples = make_scenario(disk_io_mib=100)

    for sample in samples:
        sample.disk_io = None

    assert not detect_disk_activity(
        samples,
        DiagnosticConfig(),
    )


def test_missing_partitions() -> None:
    samples = make_scenario(disk=99)

    for sample in samples:
        sample.disks = []

    assert not detect_storage_pressure(
        samples,
        DiagnosticConfig(),
    )


def test_sparse_disk_samples() -> None:
    samples = make_scenario(disk_io_mib=100)

    for sample in samples[:6]:
        sample.disk_io = None

    assert not detect_disk_activity(
        samples,
        DiagnosticConfig(),
    )


def test_empty_disk_activity() -> None:
    assert not detect_disk_activity(
        [],
        DiagnosticConfig(),
    )
