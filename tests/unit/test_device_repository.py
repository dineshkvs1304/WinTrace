from datetime import UTC, datetime, timedelta

from wintrace.collectors.hardware_models import (
    BatteryTelemetry,
    DeviceInformation,
    HardwareSnapshot,
    PowerSnapshot,
)
from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.storage.store import TelemetryStore


def test_empty_device_repository(
    store: TelemetryStore,
) -> None:
    assert store.devices.latest_processes() is None
    assert store.devices.latest_hardware() is None
    assert store.devices.latest_power() is None


def test_process_roundtrip(
    store: TelemetryStore,
) -> None:
    snapshot = ProcessSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=5,
        discovered_processes=0,
        collected_processes=0,
        inaccessible_processes=0,
        vanished_processes=0,
        baseline_established=False,
        processes=[],
    )

    store.devices.insert_processes(snapshot)

    assert store.devices.latest_processes() == snapshot


def test_hardware_roundtrip(
    store: TelemetryStore,
) -> None:
    snapshot = HardwareSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=10,
        device=DeviceInformation(
            manufacturer="Test",
            model="Test device",
        ),
        processors=[],
        memory_modules=[],
        storage_devices=[],
        graphics_devices=[],
    )

    store.devices.insert_hardware(snapshot)

    assert store.devices.latest_hardware() == snapshot


def test_power_roundtrip(
    store: TelemetryStore,
) -> None:
    snapshot = PowerSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=5,
        battery=BatteryTelemetry(
            available=True,
            charge_percent=80,
            plugged_in=False,
        ),
    )

    store.devices.insert_power(snapshot)

    assert store.devices.latest_power() == snapshot


def test_unavailable_battery(
    store: TelemetryStore,
) -> None:
    snapshot = PowerSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=5,
        battery=BatteryTelemetry(
            available=False,
        ),
    )

    store.devices.insert_power(snapshot)

    assert store.devices.latest_power() == snapshot


def test_power_history(
    store: TelemetryStore,
) -> None:
    snapshot = PowerSnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=5,
        battery=BatteryTelemetry(
            available=True,
            charge_percent=75,
        ),
    )

    store.devices.insert_power(snapshot)

    history = store.devices.power_history(
        snapshot.timestamp - timedelta(minutes=1),
        snapshot.timestamp + timedelta(minutes=1),
    )

    assert history == [snapshot]
