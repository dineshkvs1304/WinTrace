from typing import Any

from wintrace.collectors.hardware_models import BatteryHealth
from wintrace.collectors.hardware_utils import (
    battery_health_percent,
    battery_wear_percent,
    optional_int,
    optional_text,
)
from wintrace.collectors.windows_cim import (
    CimClient,
    WindowsQueryError,
)


class BatteryHealthCollector:
    def __init__(self, client: CimClient | None = None) -> None:
        self.client = client or CimClient()

    def _query(
        self,
        class_name: str,
        properties: tuple[str, ...],
        warnings: list[str],
    ) -> list[dict[str, Any]]:
        try:
            return self.client.query(
                class_name,
                properties,
                namespace="root/wmi",
            )

        except WindowsQueryError:
            warnings.append(f"{class_name} is unavailable on this device")

            return []

    def collect(
        self,
        warnings: list[str],
    ) -> list[BatteryHealth]:
        static_data = self._query(
            "BatteryStaticData",
            ("InstanceName", "DesignedCapacity"),
            warnings,
        )

        full_charge_data = self._query(
            "BatteryFullChargedCapacity",
            ("InstanceName", "FullChargedCapacity"),
            warnings,
        )

        cycle_data = self._query(
            "BatteryCycleCount",
            ("InstanceName", "CycleCount"),
            warnings,
        )

        records: dict[str, dict[str, Any]] = {}

        for row in static_data + full_charge_data + cycle_data:
            name = optional_text(row.get("InstanceName"))

            if name is None:
                continue

            records.setdefault(name, {}).update(row)

        batteries: list[BatteryHealth] = []

        for name, row in sorted(records.items()):
            design = optional_int(
                row.get("DesignedCapacity"),
                minimum=1,
                maximum=4294967294,
            )

            full_charge = optional_int(
                row.get("FullChargedCapacity"),
                minimum=1,
                maximum=4294967294,
            )

            cycles = optional_int(
                row.get("CycleCount"),
                maximum=4294967294,
            )

            health = battery_health_percent(
                design,
                full_charge,
            )

            batteries.append(
                BatteryHealth(
                    instance_name=name,
                    design_capacity_mwh=design,
                    full_charge_capacity_mwh=full_charge,
                    cycle_count=cycles,
                    health_percent=health,
                    wear_percent=battery_wear_percent(health),
                )
            )

        return batteries
