from datetime import timedelta

from wintrace.collectors.hardware_models import (
    BatteryTelemetry,
    PowerSnapshot,
)
from wintrace.collectors.models import (
    DiskPartitionMetrics,
    TelemetrySnapshot,
)
from wintrace.config import settings
from wintrace.diagnostics.recommendations import (
    RecommendationEngine,
    sustained_usage,
)
from wintrace.storage.models import SystemHistoryPoint


def make_history(
    snapshot: TelemetrySnapshot,
    cpu: float,
    memory: float,
) -> list[SystemHistoryPoint]:
    return [
        SystemHistoryPoint(
            timestamp=snapshot.timestamp - timedelta(seconds=10 - index),
            cpu_percent=cpu,
            memory_percent=memory,
            memory_used_bytes=snapshot.memory.used_bytes,
            process_count=snapshot.system.process_count,
            disk_read_bps=None,
            disk_write_bps=None,
            network_sent_bps=None,
            network_received_bps=None,
        )
        for index in range(10)
    ]


def test_sustained_usage() -> None:
    assert sustained_usage(
        [90, 91, 92, 95, 40],
        threshold=85,
    )


def test_insufficient_samples() -> None:
    assert not sustained_usage(
        [99, 99],
        threshold=85,
    )


def test_cpu_recommendation(
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    report = RecommendationEngine().generate(
        latest=telemetry_snapshot,
        history=make_history(
            telemetry_snapshot,
            cpu=100,
            memory=0,
        ),
    )

    assert any(item.code == "CPU_HIGH" for item in report.recommendations)


def test_memory_recommendation(
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    report = RecommendationEngine().generate(
        latest=telemetry_snapshot,
        history=make_history(
            telemetry_snapshot,
            cpu=0,
            memory=100,
        ),
    )

    assert any(item.code == "MEMORY_HIGH" for item in report.recommendations)


def test_normal_system(
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    telemetry_snapshot.disks = []

    report = RecommendationEngine().generate(
        latest=telemetry_snapshot,
        history=make_history(
            telemetry_snapshot,
            cpu=settings.cpu_warning_percent / 2,
            memory=settings.memory_warning_percent / 2,
        ),
    )

    assert not report.recommendations


def test_storage_recommendation(
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    telemetry_snapshot.disks = [
        DiskPartitionMetrics(
            device="C:",
            mountpoint="C:",
            filesystem="NTFS",
            total_bytes=1000,
            used_bytes=990,
            free_bytes=10,
            utilization_percent=99,
        )
    ]

    report = RecommendationEngine().generate(
        latest=telemetry_snapshot,
        history=[],
    )

    assert any(
        item.category == "storage" and item.priority == "high" for item in report.recommendations
    )


def test_battery_recommendation(
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    power = PowerSnapshot(
        timestamp=telemetry_snapshot.timestamp,
        collection_duration_ms=1,
        battery=BatteryTelemetry(
            available=True,
            charge_percent=20,
            plugged_in=False,
        ),
        active_power_plan=None,
    )

    report = RecommendationEngine().generate(
        latest=telemetry_snapshot,
        history=[],
        power=power,
    )

    assert any(item.code == "BATTERY_LOW" for item in report.recommendations)
