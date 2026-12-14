import pytest

from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.resource_rules import (
    detect_cpu_pressure,
    detect_memory_pressure,
)
from wintrace.diagnostics.scenarios import make_scenario


@pytest.mark.parametrize(
    ("cpu", "severity"),
    [
        (20, None),
        (84, None),
        (85, "warning"),
        (90, "warning"),
        (95, "critical"),
        (100, "critical"),
    ],
)
def test_cpu_thresholds(
    cpu: float,
    severity: str | None,
) -> None:
    findings = detect_cpu_pressure(
        make_scenario(cpu=cpu),
        DiagnosticConfig(),
    )

    if severity is None:
        assert not findings
    else:
        assert len(findings) == 1
        assert findings[0].severity == severity
        assert findings[0].code == "CPU_SATURATION"


@pytest.mark.parametrize(
    ("memory", "severity"),
    [
        (40, None),
        (80, None),
        (85, "warning"),
        (90, "warning"),
        (95, "critical"),
        (99, "critical"),
    ],
)
def test_memory_thresholds(
    memory: float,
    severity: str | None,
) -> None:
    findings = detect_memory_pressure(
        make_scenario(memory=memory),
        DiagnosticConfig(),
    )

    if severity is None:
        assert not findings
    else:
        assert len(findings) == 1
        assert findings[0].severity == severity


def test_cpu_transient_spike() -> None:
    samples = make_scenario(cpu=20)

    samples[0].cpu.utilization_percent = 100

    assert not detect_cpu_pressure(
        samples,
        DiagnosticConfig(),
    )


def test_memory_insufficient_samples() -> None:
    assert not detect_memory_pressure(
        make_scenario(memory=99, samples=2),
        DiagnosticConfig(),
    )


def test_low_available_memory() -> None:
    samples = make_scenario(memory=80)

    for sample in samples:
        sample.memory.available_bytes = 500 * 1024**2

    findings = detect_memory_pressure(
        samples,
        DiagnosticConfig(),
    )

    assert findings

    assert any(evidence.metric == "available_memory" for evidence in findings[0].evidence)
