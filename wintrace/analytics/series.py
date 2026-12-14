import math
from datetime import UTC

from wintrace.analytics.models import MetricPoint, MetricSeries
from wintrace.collectors.models import TelemetrySnapshot

MIB = 1024**2


def normalize_points(
    points: list[MetricPoint],
) -> list[MetricPoint]:
    unique: dict[object, MetricPoint] = {}

    for point in points:
        if not math.isfinite(point.value):
            continue

        if point.timestamp.utcoffset() is None:
            raise ValueError("Metric timestamps must be timezone-aware")

        timestamp = point.timestamp.astimezone(UTC)

        unique[timestamp] = MetricPoint(
            timestamp=timestamp,
            value=point.value,
        )

    return sorted(
        unique.values(),
        key=lambda point: point.timestamp,
    )


def extract_metric_series(
    snapshots: list[TelemetrySnapshot],
) -> list[MetricSeries]:
    metrics: dict[str, MetricSeries] = {
        "cpu_utilization": MetricSeries(
            name="cpu_utilization",
            unit="%",
            points=[],
        ),
        "memory_utilization": MetricSeries(
            name="memory_utilization",
            unit="%",
            points=[],
        ),
        "available_memory": MetricSeries(
            name="available_memory",
            unit="MiB",
            points=[],
        ),
        "disk_throughput": MetricSeries(
            name="disk_throughput",
            unit="MiB/s",
            points=[],
        ),
        "network_throughput": MetricSeries(
            name="network_throughput",
            unit="MiB/s",
            points=[],
        ),
        "process_count": MetricSeries(
            name="process_count",
            unit="processes",
            points=[],
        ),
    }

    for snapshot in snapshots:
        values = {
            "cpu_utilization": snapshot.cpu.utilization_percent,
            "memory_utilization": snapshot.memory.utilization_percent,
            "available_memory": snapshot.memory.available_bytes / MIB,
            "process_count": float(snapshot.system.process_count),
        }

        if snapshot.disk_io is not None:
            values["disk_throughput"] = (
                snapshot.disk_io.read_bytes_per_second + snapshot.disk_io.write_bytes_per_second
            ) / MIB

        if snapshot.network is not None:
            values["network_throughput"] = (
                snapshot.network.sent_bytes_per_second + snapshot.network.received_bytes_per_second
            ) / MIB

        for name, value in values.items():
            metrics[name].points.append(
                MetricPoint(
                    timestamp=snapshot.timestamp,
                    value=value,
                )
            )

    for series in metrics.values():
        series.points = normalize_points(series.points)

    return list(metrics.values())
