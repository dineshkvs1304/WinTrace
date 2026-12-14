from datetime import UTC, datetime, timedelta

from wintrace.collectors.models import (
    CpuMetrics,
    DiskIoMetrics,
    DiskPartitionMetrics,
    MemoryMetrics,
    SystemMetrics,
    TelemetrySnapshot,
)

MIB = 1024**2
GIB = 1024**3


def make_scenario(
    cpu: float = 20.0,
    memory: float = 50.0,
    disk: float = 40.0,
    disk_io_mib: float = 2.0,
    samples: int = 10,
    interval: float = 2.0,
) -> list[TelemetrySnapshot]:
    start = datetime.now(UTC)

    total_memory = 16 * GIB
    used_memory = int(total_memory * memory / 100)

    total_disk = 100 * GIB
    used_disk = int(total_disk * disk / 100)

    snapshots: list[TelemetrySnapshot] = []

    for index in range(samples):
        snapshots.append(
            TelemetrySnapshot(
                timestamp=start + timedelta(seconds=index * interval),
                collection_duration_ms=5.0,
                rate_interval_seconds=interval,
                cpu=CpuMetrics(
                    utilization_percent=cpu,
                    per_core_percent=[cpu] * 8,
                    physical_cores=4,
                    logical_cores=8,
                ),
                memory=MemoryMetrics(
                    total_bytes=total_memory,
                    available_bytes=total_memory - used_memory,
                    used_bytes=used_memory,
                    utilization_percent=memory,
                    swap_total_bytes=4 * GIB,
                    swap_used_bytes=0,
                    swap_percent=0,
                ),
                disks=[
                    DiskPartitionMetrics(
                        device="D:",
                        mountpoint="D:\\",
                        filesystem="NTFS",
                        total_bytes=total_disk,
                        used_bytes=used_disk,
                        free_bytes=total_disk - used_disk,
                        utilization_percent=disk,
                    )
                ],
                disk_io=DiskIoMetrics(
                    read_bytes_per_second=disk_io_mib * MIB / 2,
                    write_bytes_per_second=disk_io_mib * MIB / 2,
                    reads_per_second=10,
                    writes_per_second=10,
                ),
                system=SystemMetrics(
                    uptime_seconds=3600 + index * interval,
                    process_count=200,
                ),
            )
        )

    return snapshots
