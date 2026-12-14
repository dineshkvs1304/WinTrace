from wintrace.collectors.hardware_models import PowerSnapshot
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.models import (
    DiagnosticEvidence,
    DiagnosticFinding,
    Severity,
)


def detect_power_conditions(
    samples: list[PowerSnapshot],
    config: DiagnosticConfig,
) -> list[DiagnosticFinding]:
    if not samples:
        return []

    latest = max(samples, key=lambda sample: sample.timestamp)

    battery = latest.battery

    if not battery.available:
        return []

    if battery.plugged_in is not False:
        return []

    charge = battery.charge_percent

    if charge is None:
        return []

    findings: list[DiagnosticFinding] = []

    if charge <= config.battery_warning:
        severity: Severity = "critical" if charge <= config.battery_critical else "warning"

        threshold = config.battery_critical if severity == "critical" else config.battery_warning

        findings.append(
            DiagnosticFinding(
                code="LOW_BATTERY",
                category="power",
                severity=severity,
                title="Low battery charge",
                description=(
                    "The device is running on battery power below the configured charge threshold."
                ),
                window_start=latest.timestamp,
                window_end=latest.timestamp,
                evidence=[
                    DiagnosticEvidence(
                        metric="battery_charge",
                        observed_value=charge,
                        threshold=threshold,
                        unit="%",
                    )
                ],
            )
        )

    if (
        battery.discharging is True
        and battery.discharge_rate_mw is not None
        and battery.discharge_rate_mw > 0
    ):
        findings.append(
            DiagnosticFinding(
                code="BATTERY_DISCHARGE_OBSERVATION",
                category="power",
                severity="information",
                title="Battery discharge measurement",
                description=("The battery controller reported a discharge rate."),
                window_start=latest.timestamp,
                window_end=latest.timestamp,
                evidence=[
                    DiagnosticEvidence(
                        metric="battery_discharge_rate",
                        observed_value=(battery.discharge_rate_mw / 1000),
                        unit="W",
                    )
                ],
                limitations=[
                    "Battery discharge is not CPU package power.",
                    "One measurement cannot establish abnormal drain.",
                ],
            )
        )

    return findings
