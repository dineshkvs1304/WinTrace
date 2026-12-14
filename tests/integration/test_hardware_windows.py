import platform

import pytest

from wintrace.collectors.hardware import HardwareCollector
from wintrace.collectors.hardware_models import (
    HardwareSnapshot,
    PowerSnapshot,
)
from wintrace.collectors.power import PowerCollector

pytestmark = pytest.mark.skipif(
    platform.system() != "Windows",
    reason="Requires Windows hardware interfaces",
)


@pytest.fixture(scope="module")
def hardware() -> HardwareSnapshot:
    return HardwareCollector().collect()


@pytest.fixture(scope="module")
def power() -> PowerSnapshot:
    return PowerCollector().collect()


def test_real_device_information(
    hardware: HardwareSnapshot,
) -> None:
    assert hardware.device.manufacturer
    assert hardware.device.operating_system
    assert hardware.device.total_memory_bytes is not None
    assert hardware.device.total_memory_bytes > 0


def test_real_processor_information(
    hardware: HardwareSnapshot,
) -> None:
    assert hardware.processors

    for processor in hardware.processors:
        assert processor.name
        assert processor.logical_processors is not None
        assert processor.logical_processors > 0


def test_real_memory_modules(
    hardware: HardwareSnapshot,
) -> None:
    if not hardware.memory_modules:
        pytest.skip("Memory module inventory unavailable")

    for module in hardware.memory_modules:
        assert module.capacity_bytes is not None
        assert module.capacity_bytes > 0


def test_real_storage_devices(
    hardware: HardwareSnapshot,
) -> None:
    assert hardware.storage_devices


def test_real_battery_health(
    hardware: HardwareSnapshot,
) -> None:
    if not hardware.battery_health:
        pytest.skip("Battery health information unavailable")

    for battery in hardware.battery_health:
        if battery.health_percent is not None:
            assert battery.health_percent > 0

        if battery.wear_percent is not None:
            assert 0 <= battery.wear_percent <= 100


def test_real_power_plan(power: PowerSnapshot) -> None:
    assert power.active_power_plan is not None
    assert power.active_power_plan.name


def test_real_battery_status(power: PowerSnapshot) -> None:
    if not power.battery.available:
        pytest.skip("Device does not expose battery information")

    assert power.battery.charge_percent is not None
    assert 0 <= power.battery.charge_percent <= 100


def test_hardware_json_roundtrip(
    hardware: HardwareSnapshot,
) -> None:
    restored = HardwareSnapshot.model_validate_json(hardware.model_dump_json())

    assert restored == hardware


def test_power_json_roundtrip(
    power: PowerSnapshot,
) -> None:
    restored = PowerSnapshot.model_validate_json(power.model_dump_json())

    assert restored == power
