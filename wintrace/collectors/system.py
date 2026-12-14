import logging
import time
from datetime import UTC, datetime

import psutil

from wintrace.collectors.models import (
    CpuMetrics,
    DiskIoMetrics,
    DiskPartitionMetrics,
    MemoryMetrics,
    NetworkMetrics,
    SystemMetrics,
    TelemetrySnapshot,
)
from wintrace.collectors.rates import (
    DiskCounters,
    NetworkCounters,
    counter_rate,
    counter_reset_detected,
)

logger = logging.getLogger(__name__)


class SystemCollector:
    """Collects system metrics and calculates rates between samples."""

    def __init__(self) -> None:
        self._previous_disk: DiskCounters | None = None
        self._previous_network: NetworkCounters | None = None

        self._previous_disk_time: float | None = None
        self._previous_network_time: float | None = None

        self._previous_sample_time: float | None = None

        # Establish the initial CPU timing baseline.
        psutil.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None, percpu=True)

    def collect_cpu(self) -> CpuMetrics:
        frequency = psutil.cpu_freq()

        return CpuMetrics(
            utilization_percent=psutil.cpu_percent(interval=None),
            per_core_percent=psutil.cpu_percent(
                interval=None,
                percpu=True,
            ),
            physical_cores=psutil.cpu_count(logical=False),
            logical_cores=psutil.cpu_count(logical=True),
            current_frequency_mhz=(frequency.current if frequency else None),
            min_frequency_mhz=(frequency.min if frequency else None),
            max_frequency_mhz=(frequency.max if frequency else None),
        )

    def collect_memory(self) -> MemoryMetrics:
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        return MemoryMetrics(
            total_bytes=memory.total,
            available_bytes=memory.available,
            used_bytes=memory.used,
            utilization_percent=memory.percent,
            swap_total_bytes=swap.total,
            swap_used_bytes=swap.used,
            swap_percent=swap.percent,
        )

    def collect_disks(
        self,
        warnings: list[str],
    ) -> list[DiskPartitionMetrics]:
        partitions: list[DiskPartitionMetrics] = []

        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)

            except (OSError, psutil.Error) as error:
                message = f"Unable to read disk {partition.mountpoint}: {error}"

                warnings.append(message)
                logger.debug(message)
                continue

            partitions.append(
                DiskPartitionMetrics(
                    device=partition.device,
                    mountpoint=partition.mountpoint,
                    filesystem=partition.fstype,
                    total_bytes=usage.total,
                    used_bytes=usage.used,
                    free_bytes=usage.free,
                    utilization_percent=usage.percent,
                )
            )

        return partitions

    def collect_disk_io(
        self,
        warnings: list[str],
    ) -> DiskIoMetrics | None:
        raw = psutil.disk_io_counters(nowrap=False)
        current_time = time.monotonic()

        if raw is None:
            self._previous_disk = None
            self._previous_disk_time = None

            warnings.append("Disk I/O counters unavailable")
            return None

        current = DiskCounters(
            read_bytes=raw.read_bytes,
            write_bytes=raw.write_bytes,
            read_count=raw.read_count,
            write_count=raw.write_count,
        )

        previous = self._previous_disk
        previous_time = self._previous_disk_time

        self._previous_disk = current
        self._previous_disk_time = current_time

        if previous is None or previous_time is None:
            return None

        elapsed = current_time - previous_time

        if elapsed <= 0:
            return None

        if counter_reset_detected(
            (
                current.read_bytes,
                current.write_bytes,
                current.read_count,
                current.write_count,
            ),
            (
                previous.read_bytes,
                previous.write_bytes,
                previous.read_count,
                previous.write_count,
            ),
        ):
            warnings.append("Disk counters reset; rate sample skipped")
            return None

        return DiskIoMetrics(
            read_bytes_per_second=counter_rate(
                current.read_bytes,
                previous.read_bytes,
                elapsed,
            ),
            write_bytes_per_second=counter_rate(
                current.write_bytes,
                previous.write_bytes,
                elapsed,
            ),
            reads_per_second=counter_rate(
                current.read_count,
                previous.read_count,
                elapsed,
            ),
            writes_per_second=counter_rate(
                current.write_count,
                previous.write_count,
                elapsed,
            ),
        )

    def collect_network(
        self,
        warnings: list[str],
    ) -> NetworkMetrics | None:
        raw = psutil.net_io_counters(nowrap=False)
        current_time = time.monotonic()

        if raw is None:
            self._previous_network = None
            self._previous_network_time = None

            warnings.append("Network counters unavailable")
            return None

        current = NetworkCounters(
            bytes_sent=raw.bytes_sent,
            bytes_received=raw.bytes_recv,
            packets_sent=raw.packets_sent,
            packets_received=raw.packets_recv,
        )

        previous = self._previous_network
        previous_time = self._previous_network_time

        self._previous_network = current
        self._previous_network_time = current_time

        if previous is None or previous_time is None:
            return None

        elapsed = current_time - previous_time

        if elapsed <= 0:
            return None

        if counter_reset_detected(
            (
                current.bytes_sent,
                current.bytes_received,
                current.packets_sent,
                current.packets_received,
            ),
            (
                previous.bytes_sent,
                previous.bytes_received,
                previous.packets_sent,
                previous.packets_received,
            ),
        ):
            warnings.append("Network counters reset; rate sample skipped")
            return None

        return NetworkMetrics(
            sent_bytes_per_second=counter_rate(
                current.bytes_sent,
                previous.bytes_sent,
                elapsed,
            ),
            received_bytes_per_second=counter_rate(
                current.bytes_received,
                previous.bytes_received,
                elapsed,
            ),
            sent_packets_per_second=counter_rate(
                current.packets_sent,
                previous.packets_sent,
                elapsed,
            ),
            received_packets_per_second=counter_rate(
                current.packets_received,
                previous.packets_received,
                elapsed,
            ),
            receive_errors=raw.errin,
            send_errors=raw.errout,
            dropped_incoming_packets=raw.dropin,
            dropped_outgoing_packets=raw.dropout,
        )

    def collect_system(self) -> SystemMetrics:
        uptime = max(0.0, time.time() - psutil.boot_time())

        return SystemMetrics(
            uptime_seconds=uptime,
            process_count=len(psutil.pids()),
        )

    def collect(self) -> TelemetrySnapshot:
        started = time.monotonic()
        timestamp = datetime.now(UTC)

        warnings: list[str] = []

        previous_time = self._previous_sample_time
        self._previous_sample_time = started

        elapsed = started - previous_time if previous_time is not None else None

        cpu = self.collect_cpu()
        memory = self.collect_memory()
        disks = self.collect_disks(warnings)
        disk_io = self.collect_disk_io(warnings)
        network = self.collect_network(warnings)
        system = self.collect_system()

        duration_ms = (time.monotonic() - started) * 1000

        return TelemetrySnapshot(
            timestamp=timestamp,
            collection_duration_ms=duration_ms,
            rate_interval_seconds=(elapsed if elapsed is not None and elapsed > 0 else None),
            cpu=cpu,
            memory=memory,
            disks=disks,
            disk_io=disk_io,
            network=network,
            system=system,
            warnings=warnings,
        )
