from collections import defaultdict

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.evidence import (
    build_evidence,
    evaluate_sustained,
)
from wintrace.diagnostics.models import DiagnosticFinding, Severity

MIB = 1024**2


def detect_storage_pressure(
    samples: list[TelemetrySnapshot],
    config: DiagnosticConfig,
) -> list[DiagnosticFinding]:
    partitions: dict[str, list[float]] = defaultdict(list)

    for sample in samples:
        for disk in sample.disks:
            if disk.total_bytes > 0:
                partitions[disk.mountpoint].append(disk.utilization_percent)

    findings: list[DiagnosticFinding] = []

    for mountpoint, values in sorted(partitions.items()):
        if len(values) / len(samples) < config.sustained_fraction:
            continue

        thresholds: tuple[tuple[float, Severity], ...] = (
            (config.disk_critical, "critical"),
            (config.disk_warning, "warning"),
        )

        for threshold, severity in thresholds:
            result = evaluate_sustained(
                values,
                threshold,
                config.minimum_samples,
                config.sustained_fraction,
            )

            if result is None or not result.sustained:
                continue

            findings.append(
                DiagnosticFinding(
                    code="STORAGE_CAPACITY_PRESSURE",
                    category="storage",
                    severity=severity,
                    title=f"Low free storage on {mountpoint}",
                    description=(
                        f"Partition {mountpoint} consistently "
                        "exceeded the storage utilization threshold."
                    ),
                    window_start=samples[0].timestamp,
                    window_end=samples[-1].timestamp,
                    evidence=[
                        build_evidence(
                            f"disk_utilization:{mountpoint}",
                            result,
                            threshold,
                            "%",
                        )
                    ],
                    limitations=[
                        "Capacity pressure does not establish disk latency.",
                    ],
                )
            )

            break

    return findings


def detect_disk_activity(
    samples: list[TelemetrySnapshot],
    config: DiagnosticConfig,
) -> list[DiagnosticFinding]:
    if not samples:
        return []

    values = [
        (sample.disk_io.read_bytes_per_second + sample.disk_io.write_bytes_per_second) / MIB
        for sample in samples
        if sample.disk_io is not None
    ]

    if len(values) / len(samples) < config.sustained_fraction:
        return []

    result = evaluate_sustained(
        values,
        config.disk_activity_mib_per_second,
        config.minimum_samples,
        config.sustained_fraction,
    )

    if result is None or not result.sustained:
        return []

    return [
        DiagnosticFinding(
            code="ELEVATED_DISK_ACTIVITY",
            category="disk_io",
            severity="information",
            title="Sustained elevated disk activity",
            description=(
                "Combined disk read and write throughput "
                "exceeded the configured observation threshold."
            ),
            window_start=samples[0].timestamp,
            window_end=samples[-1].timestamp,
            evidence=[
                build_evidence(
                    "combined_disk_throughput",
                    result,
                    config.disk_activity_mib_per_second,
                    "MiB/s",
                )
            ],
            limitations=[
                "Throughput alone cannot establish disk saturation.",
                "Disk latency and queue depth are not measured here.",
            ],
        )
    ]
