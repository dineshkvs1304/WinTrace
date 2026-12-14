import time
from datetime import UTC, datetime

import psutil

from wintrace.collectors.hardware_models import (
    BatteryTelemetry,
    PowerSnapshot,
)
from wintrace.collectors.hardware_utils import (
    optional_bool,
    optional_int,
)
from wintrace.collectors.power_plan import (
    PowerPlanError,
    get_active_power_plan,
)
from wintrace.collectors.windows_cim import (
    CimClient,
    WindowsQueryError,
)


class PowerCollector:
    """Reads battery and power status without changing settings."""

    def __init__(self, client: CimClient | None = None) -> None:
        self.client = client or CimClient()

    def collect_battery(
        self,
        warnings: list[str],
    ) -> BatteryTelemetry:
        try:
            battery = psutil.sensors_battery()

        except (OSError, psutil.Error):
            warnings.append("Basic battery information unavailable")

            battery = None

        if battery is None:
            return BatteryTelemetry(available=False)

        remaining = optional_int(battery.secsleft)

        telemetry = BatteryTelemetry(
            available=True,
            charge_percent=battery.percent,
            plugged_in=battery.power_plugged,
            remaining_seconds=remaining,
        )

        try:
            rows = self.client.query(
                "BatteryStatus",
                (
                    "Active",
                    "Charging",
                    "Discharging",
                    "Voltage",
                    "ChargeRate",
                    "DischargeRate",
                    "RemainingCapacity",
                ),
                namespace="root/wmi",
            )

        except WindowsQueryError:
            warnings.append("Advanced battery telemetry unavailable")

            return telemetry

        active_rows = [row for row in rows if optional_bool(row.get("Active")) is not False]

        if len(active_rows) != 1:
            warnings.append("Advanced battery metrics require one active battery")

            return telemetry

        row = active_rows[0]

        return BatteryTelemetry(
            available=True,
            charge_percent=telemetry.charge_percent,
            plugged_in=telemetry.plugged_in,
            remaining_seconds=telemetry.remaining_seconds,
            charging=optional_bool(row.get("Charging")),
            discharging=optional_bool(row.get("Discharging")),
            voltage_mv=optional_int(
                row.get("Voltage"),
                minimum=1,
                maximum=4294967294,
            ),
            charge_rate_mw=optional_int(
                row.get("ChargeRate"),
                maximum=2147483647,
            ),
            discharge_rate_mw=optional_int(
                row.get("DischargeRate"),
                maximum=2147483647,
            ),
            remaining_capacity_mwh=optional_int(
                row.get("RemainingCapacity"),
                maximum=4294967294,
            ),
        )

    def collect(self) -> PowerSnapshot:
        started = time.monotonic()
        timestamp = datetime.now(UTC)

        warnings: list[str] = []

        battery = self.collect_battery(warnings)

        try:
            power_plan = get_active_power_plan()

        except PowerPlanError:
            power_plan = None

            warnings.append("Active Windows power plan unavailable")

        return PowerSnapshot(
            timestamp=timestamp,
            collection_duration_ms=(time.monotonic() - started) * 1000,
            battery=battery,
            active_power_plan=power_plan,
            warnings=warnings,
        )
