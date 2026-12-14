from datetime import timedelta

from wintrace.collectors.event_models import WindowsEvent
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.correlation import (
    correlate_events,
    detect_reliability_conditions,
)
from wintrace.diagnostics.resource_rules import detect_memory_pressure
from wintrace.diagnostics.scenarios import make_scenario


def test_related_event() -> None:
    samples = make_scenario(memory=99)

    finding = detect_memory_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    event = WindowsEvent(
        channel="System",
        provider="Microsoft-Windows-Resource-Exhaustion-Detector",
        event_id=2004,
        timestamp=samples[2].timestamp,
        level=3,
        severity="warning",
        category="resource_exhaustion",
    )

    related = correlate_events(
        finding,
        [event],
        DiagnosticConfig(),
    )

    assert len(related) == 1
    assert related[0].event_id == 2004


def test_unrelated_event_category() -> None:
    samples = make_scenario(memory=99)

    finding = detect_memory_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    event = WindowsEvent(
        channel="System",
        provider="Disk",
        event_id=7,
        timestamp=samples[2].timestamp,
        category="storage_error",
        severity="error",
    )

    assert not correlate_events(
        finding,
        [event],
        DiagnosticConfig(),
    )


def test_event_outside_window() -> None:
    samples = make_scenario(memory=99)

    finding = detect_memory_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    event = WindowsEvent(
        channel="System",
        provider="Resource-Exhaustion",
        event_id=2004,
        timestamp=samples[0].timestamp - timedelta(hours=1),
        category="resource_exhaustion",
        severity="warning",
    )

    assert not correlate_events(
        finding,
        [event],
        DiagnosticConfig(),
    )


def test_critical_reliability_event() -> None:
    samples = make_scenario()

    event = WindowsEvent(
        channel="System",
        provider="Microsoft-Windows-Kernel-Power",
        event_id=41,
        timestamp=samples[2].timestamp,
        category="unexpected_shutdown",
        severity="critical",
    )

    findings = detect_reliability_conditions(
        [event],
        samples[0].timestamp,
        samples[-1].timestamp,
    )

    assert len(findings) == 1
    assert findings[0].severity == "critical"


def test_empty_reliability_events() -> None:
    samples = make_scenario()

    assert not detect_reliability_conditions(
        [],
        samples[0].timestamp,
        samples[-1].timestamp,
    )
