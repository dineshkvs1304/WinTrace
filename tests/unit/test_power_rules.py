from datetime import UTC, datetime

import pytest

from wintrace.collectors.hardware_models import (
    BatteryTelemetry,
    PowerSnapshot,
)
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.power_rules import detect_power_conditions


def make_power(
    charge: float | None = 50,
    plugged: bool | None = False,
    available: bool = True,
    rate: int | None = None,
) -> PowerSnapshot:
    return PowerSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=1,
        battery=BatteryTelemetry(
            available=available,
            charge_percent=charge,
            plugged_in=plugged,
            discharging=plugged is False,
            discharge_rate_mw=rate,
        ),
    )


@pytest.mark.parametrize(
    ("charge", "severity"),
    [
        (50, None),
        (21, None),
        (20, "warning"),
        (15, "warning"),
        (10, "critical"),
        (5, "critical"),
    ],
)
def test_battery_thresholds(
    charge: float,
    severity: str | None,
) -> None:
    findings = detect_power_conditions(
        [make_power(charge=charge)],
        DiagnosticConfig(),
    )

    if severity is None:
        assert not findings
    else:
        assert findings[0].severity == severity


def test_plugged_in_battery() -> None:
    assert not detect_power_conditions(
        [make_power(charge=5, plugged=True)],
        DiagnosticConfig(),
    )


def test_no_battery() -> None:
    assert not detect_power_conditions(
        [make_power(available=False)],
        DiagnosticConfig(),
    )


def test_unknown_charge() -> None:
    assert not detect_power_conditions(
        [make_power(charge=None)],
        DiagnosticConfig(),
    )


def test_unknown_power_source() -> None:
    assert not detect_power_conditions(
        [make_power(charge=5, plugged=None)],
        DiagnosticConfig(),
    )


def test_discharge_observation() -> None:
    findings = detect_power_conditions(
        [make_power(rate=12000)],
        DiagnosticConfig(),
    )

    assert findings[0].code == "BATTERY_DISCHARGE_OBSERVATION"
    assert findings[0].evidence[0].observed_value == 12


def test_empty_power_samples() -> None:
    assert not detect_power_conditions(
        [],
        DiagnosticConfig(),
    )
