import time
from datetime import UTC, datetime
from typing import Any

from wintrace.collectors.battery_health import BatteryHealthCollector
from wintrace.collectors.hardware_models import (
    BiosInformation,
    DeviceInformation,
    GraphicsDevice,
    HardwareSnapshot,
    MemoryModule,
    ProcessorInformation,
    StorageDevice,
)
from wintrace.collectors.hardware_utils import (
    optional_int,
    optional_text,
)
from wintrace.collectors.windows_cim import (
    CimClient,
    WindowsQueryError,
)


class HardwareCollector:
    """Collects read-only Windows hardware inventory."""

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
            )

        except WindowsQueryError:
            warnings.append(f"Could not query {class_name}")

            return []

    def collect(self) -> HardwareSnapshot:
        started = time.monotonic()
        timestamp = datetime.now(UTC)

        warnings: list[str] = []

        computers = self._query(
            "Win32_ComputerSystem",
            (
                "Manufacturer",
                "Model",
                "SystemType",
                "TotalPhysicalMemory",
            ),
            warnings,
        )

        operating_systems = self._query(
            "Win32_OperatingSystem",
            (
                "Caption",
                "Version",
                "BuildNumber",
                "OSArchitecture",
            ),
            warnings,
        )

        computer = computers[0] if computers else {}
        os_info = operating_systems[0] if operating_systems else {}

        device = DeviceInformation(
            manufacturer=optional_text(computer.get("Manufacturer")),
            model=optional_text(computer.get("Model")),
            architecture=optional_text(os_info.get("OSArchitecture") or computer.get("SystemType")),
            operating_system=optional_text(os_info.get("Caption")),
            os_version=optional_text(os_info.get("Version")),
            os_build=optional_text(os_info.get("BuildNumber")),
            total_memory_bytes=optional_int(
                computer.get("TotalPhysicalMemory"),
                minimum=1,
            ),
        )

        processor_rows = self._query(
            "Win32_Processor",
            (
                "Name",
                "Manufacturer",
                "NumberOfCores",
                "NumberOfLogicalProcessors",
                "MaxClockSpeed",
                "CurrentClockSpeed",
                "L2CacheSize",
                "L3CacheSize",
            ),
            warnings,
        )

        processors = [
            ProcessorInformation(
                name=optional_text(row.get("Name")),
                manufacturer=optional_text(row.get("Manufacturer")),
                physical_cores=optional_int(row.get("NumberOfCores"), minimum=1),
                logical_processors=optional_int(
                    row.get("NumberOfLogicalProcessors"),
                    minimum=1,
                ),
                max_clock_mhz=optional_int(row.get("MaxClockSpeed"), minimum=1),
                current_clock_mhz=optional_int(row.get("CurrentClockSpeed"), minimum=1),
                l2_cache_kib=optional_int(row.get("L2CacheSize")),
                l3_cache_kib=optional_int(row.get("L3CacheSize")),
            )
            for row in processor_rows
        ]

        memory_rows = self._query(
            "Win32_PhysicalMemory",
            (
                "Manufacturer",
                "Capacity",
                "Speed",
                "ConfiguredClockSpeed",
                "DeviceLocator",
                "SMBIOSMemoryType",
            ),
            warnings,
        )

        memory_modules = [
            MemoryModule(
                manufacturer=optional_text(row.get("Manufacturer")),
                capacity_bytes=optional_int(row.get("Capacity"), minimum=1),
                speed_mhz=optional_int(row.get("Speed"), minimum=1),
                configured_speed_mhz=optional_int(
                    row.get("ConfiguredClockSpeed"),
                    minimum=1,
                ),
                device_locator=optional_text(row.get("DeviceLocator")),
                memory_type=optional_int(row.get("SMBIOSMemoryType")),
            )
            for row in memory_rows
        ]

        storage_rows = self._query(
            "Win32_DiskDrive",
            (
                "Model",
                "InterfaceType",
                "MediaType",
                "Size",
                "Status",
            ),
            warnings,
        )

        storage_devices = [
            StorageDevice(
                model=optional_text(row.get("Model")),
                interface_type=optional_text(row.get("InterfaceType")),
                media_type=optional_text(row.get("MediaType")),
                capacity_bytes=optional_int(row.get("Size"), minimum=1),
                status=optional_text(row.get("Status")),
            )
            for row in storage_rows
        ]

        graphics_rows = self._query(
            "Win32_VideoController",
            ("Name", "DriverVersion", "Status"),
            warnings,
        )

        graphics_devices = [
            GraphicsDevice(
                name=optional_text(row.get("Name")),
                driver_version=optional_text(row.get("DriverVersion")),
                status=optional_text(row.get("Status")),
            )
            for row in graphics_rows
        ]

        bios_rows = self._query(
            "Win32_BIOS",
            ("Manufacturer", "SMBIOSBIOSVersion"),
            warnings,
        )

        bios = None

        if bios_rows:
            bios = BiosInformation(
                manufacturer=optional_text(bios_rows[0].get("Manufacturer")),
                version=optional_text(bios_rows[0].get("SMBIOSBIOSVersion")),
            )

        battery_health = BatteryHealthCollector(self.client).collect(warnings)

        return HardwareSnapshot(
            timestamp=timestamp,
            collection_duration_ms=(time.monotonic() - started) * 1000,
            device=device,
            processors=processors,
            memory_modules=memory_modules,
            storage_devices=storage_devices,
            graphics_devices=graphics_devices,
            bios=bios,
            battery_health=battery_health,
            warnings=warnings,
        )
