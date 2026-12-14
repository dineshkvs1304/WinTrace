from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.models import (
    DiagnosticFinding,
    RelatedProcess,
)

MIB = 1024**2


def attribute_processes(
    finding: DiagnosticFinding,
    snapshots: list[ProcessSnapshot],
    config: DiagnosticConfig,
) -> list[RelatedProcess]:
    if finding.category not in {"cpu", "memory", "disk_io"}:
        return []

    candidates: dict[tuple[int, float], RelatedProcess] = {}

    for snapshot in snapshots:
        timestamp = snapshot.timestamp

        if not finding.window_start <= timestamp <= finding.window_end:
            continue

        for process in snapshot.processes:
            value: float | None

            if finding.category == "cpu":
                value = process.cpu_percent
                threshold = config.process_cpu_threshold
                metric = "cpu_utilization"
                unit = "%"

            elif finding.category == "memory":
                value = process.memory_bytes / MIB if process.memory_bytes is not None else None
                threshold = config.process_memory_threshold_mib
                metric = "resident_memory"
                unit = "MiB"

            else:
                rate = process.total_io_bytes_per_second

                value = rate / MIB if rate is not None else None

                threshold = 1.0
                metric = "process_io_throughput"
                unit = "MiB/s"

            if value is None or value < threshold:
                continue

            identity = (process.pid, process.create_time)

            existing = candidates.get(identity)

            if existing is not None and existing.observed_value >= value:
                continue

            candidates[identity] = RelatedProcess(
                pid=process.pid,
                name=process.name,
                create_time=process.create_time,
                metric=metric,
                observed_value=value,
                unit=unit,
                timestamp=timestamp,
            )

    return sorted(
        candidates.values(),
        key=lambda item: (-item.observed_value, item.pid),
    )[: config.maximum_related_processes]
