import time

import pytest

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.system import SystemCollector


@pytest.fixture(scope="module")
def snapshot() -> TelemetrySnapshot:
    collector = SystemCollector()

    collector.collect()
    time.sleep(1.0)

    return collector.collect()


def test_real_cpu_telemetry(
    snapshot: TelemetrySnapshot,
) -> None:
    assert 0 <= snapshot.cpu.utilization_percent <= 100
    assert snapshot.cpu.logical_cores is not None
    assert snapshot.cpu.logical_cores > 0

    assert len(snapshot.cpu.per_core_percent) > 0

    assert all(0 <= usage <= 100 for usage in snapshot.cpu.per_core_percent)


def test_real_memory_telemetry(
    snapshot: TelemetrySnapshot,
) -> None:
    memory = snapshot.memory

    assert memory.total_bytes > 0
    assert 0 <= memory.available_bytes <= memory.total_bytes
    assert 0 <= memory.used_bytes <= memory.total_bytes
    assert 0 <= memory.utilization_percent <= 100


def test_real_disk_telemetry(
    snapshot: TelemetrySnapshot,
) -> None:
    assert len(snapshot.disks) > 0

    for disk in snapshot.disks:
        assert disk.total_bytes > 0
        assert 0 <= disk.utilization_percent <= 100


def test_real_disk_io(
    snapshot: TelemetrySnapshot,
) -> None:
    if snapshot.disk_io is None:
        pytest.skip("Disk I/O rate unavailable on this device")

    assert snapshot.disk_io.read_bytes_per_second >= 0
    assert snapshot.disk_io.write_bytes_per_second >= 0


def test_real_network_telemetry(
    snapshot: TelemetrySnapshot,
) -> None:
    if snapshot.network is None:
        pytest.skip("Network rate unavailable on this device")

    assert snapshot.network.sent_bytes_per_second >= 0
    assert snapshot.network.received_bytes_per_second >= 0


def test_real_system_telemetry(
    snapshot: TelemetrySnapshot,
) -> None:
    assert snapshot.system.uptime_seconds > 0
    assert snapshot.system.process_count > 0


def test_snapshot_timing(
    snapshot: TelemetrySnapshot,
) -> None:
    assert snapshot.timestamp.tzinfo is not None
    assert snapshot.collection_duration_ms >= 0
    assert snapshot.rate_interval_seconds is not None
    assert snapshot.rate_interval_seconds >= 1.0


def test_snapshot_json_roundtrip(
    snapshot: TelemetrySnapshot,
) -> None:
    serialized = snapshot.model_dump_json()

    restored = TelemetrySnapshot.model_validate_json(serialized)

    assert restored == snapshot
