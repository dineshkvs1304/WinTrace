from unittest.mock import MagicMock

from wintrace.collectors.battery_health import BatteryHealthCollector
from wintrace.collectors.hardware import HardwareCollector
from wintrace.collectors.windows_cim import WindowsQueryError


def test_hardware_inventory() -> None:
    client = MagicMock()

    records = {
        "Win32_ComputerSystem": [
            {
                "Manufacturer": "HP",
                "Model": "Test Laptop",
                "TotalPhysicalMemory": 17179869184,
            }
        ],
        "Win32_OperatingSystem": [
            {
                "Caption": "Windows 11",
                "BuildNumber": "26300",
                "OSArchitecture": "64-bit",
            }
        ],
        "Win32_Processor": [
            {
                "Name": "Test CPU",
                "NumberOfCores": 4,
                "NumberOfLogicalProcessors": 8,
            }
        ],
        "Win32_PhysicalMemory": [
            {
                "Capacity": 8589934592,
                "ConfiguredClockSpeed": 3200,
            }
        ],
        "Win32_DiskDrive": [
            {
                "Model": "Test SSD",
                "Size": 512000000000,
            }
        ],
        "Win32_VideoController": [{"Name": "Test GPU"}],
        "Win32_BIOS": [{"SMBIOSBIOSVersion": "F.20"}],
    }

    client.query.side_effect = lambda name, properties, **kwargs: records.get(name, [])

    snapshot = HardwareCollector(client).collect()

    assert snapshot.device.manufacturer == "HP"
    assert snapshot.device.os_build == "26300"
    assert snapshot.processors[0].physical_cores == 4
    assert snapshot.processors[0].logical_processors == 8
    assert snapshot.memory_modules[0].configured_speed_mhz == 3200
    assert snapshot.storage_devices[0].model == "Test SSD"
    assert snapshot.graphics_devices[0].name == "Test GPU"

    assert snapshot.bios is not None
    assert snapshot.bios.version == "F.20"


def test_unavailable_hardware() -> None:
    client = MagicMock()
    client.query.side_effect = WindowsQueryError("Access denied")

    snapshot = HardwareCollector(client).collect()

    assert snapshot.device.manufacturer is None
    assert snapshot.processors == []
    assert snapshot.bios is None
    assert snapshot.warnings


def test_empty_hardware_inventory() -> None:
    client = MagicMock()
    client.query.return_value = []

    snapshot = HardwareCollector(client).collect()

    assert snapshot.processors == []
    assert snapshot.memory_modules == []
    assert snapshot.battery_health == []


def test_battery_health_collection() -> None:
    client = MagicMock()

    client.query.side_effect = [
        [
            {
                "InstanceName": "Battery1",
                "DesignedCapacity": 50000,
            }
        ],
        [
            {
                "InstanceName": "Battery1",
                "FullChargedCapacity": 40000,
            }
        ],
        [
            {
                "InstanceName": "Battery1",
                "CycleCount": 300,
            }
        ],
    ]

    batteries = BatteryHealthCollector(client).collect([])

    assert len(batteries) == 1
    assert batteries[0].health_percent == 80.0
    assert batteries[0].wear_percent == 20.0
    assert batteries[0].cycle_count == 300


def test_multiple_battery_identities() -> None:
    client = MagicMock()

    client.query.side_effect = [
        [
            {
                "InstanceName": "Battery1",
                "DesignedCapacity": 50000,
            },
            {
                "InstanceName": "Battery2",
                "DesignedCapacity": 30000,
            },
        ],
        [
            {
                "InstanceName": "Battery2",
                "FullChargedCapacity": 27000,
            },
            {
                "InstanceName": "Battery1",
                "FullChargedCapacity": 40000,
            },
        ],
        [],
    ]

    batteries = BatteryHealthCollector(client).collect([])

    assert len(batteries) == 2
    assert batteries[0].health_percent == 80.0
    assert batteries[1].health_percent == 90.0


def test_missing_battery_identity() -> None:
    client = MagicMock()

    client.query.side_effect = [
        [{"DesignedCapacity": 50000}],
        [],
        [],
    ]

    assert BatteryHealthCollector(client).collect([]) == []


def test_missing_cycle_count() -> None:
    client = MagicMock()

    client.query.side_effect = [
        [
            {
                "InstanceName": "Battery1",
                "DesignedCapacity": 50000,
            }
        ],
        [
            {
                "InstanceName": "Battery1",
                "FullChargedCapacity": 45000,
            }
        ],
        WindowsQueryError("Unsupported"),
    ]

    warnings: list[str] = []

    batteries = BatteryHealthCollector(client).collect(warnings)

    assert batteries[0].health_percent == 90.0
    assert batteries[0].cycle_count is None
    assert warnings


def test_unknown_capacity_sentinel() -> None:
    client = MagicMock()

    client.query.side_effect = [
        [
            {
                "InstanceName": "Battery1",
                "DesignedCapacity": 4294967295,
            }
        ],
        [
            {
                "InstanceName": "Battery1",
                "FullChargedCapacity": 40000,
            }
        ],
        [],
    ]

    batteries = BatteryHealthCollector(client).collect([])

    assert batteries[0].design_capacity_mwh is None
    assert batteries[0].health_percent is None
