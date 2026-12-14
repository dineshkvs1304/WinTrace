from wintrace.collectors.models import TelemetrySnapshot
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.evidence import (
    build_evidence,
    evaluate_sustained,
)
from wintrace.diagnostics.models import (
    DiagnosticEvidence,
    DiagnosticFinding,
    Severity,
)

MIB = 1024**2


def detect_cpu_pressure(
    samples: list[TelemetrySnapshot],
    config: DiagnosticConfig,
) -> list[DiagnosticFinding]:
    values = [sample.cpu.utilization_percent for sample in samples]

    thresholds: tuple[tuple[float, Severity], ...] = (
        (config.cpu_critical, "critical"),
        (config.cpu_warning, "warning"),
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

        return [
            DiagnosticFinding(
                code="CPU_SATURATION",
                category="cpu",
                severity=severity,
                title="Sustained CPU saturation",
                description=(
                    "CPU utilization remained above the configured "
                    "threshold across most of the observation window."
                ),
                window_start=samples[0].timestamp,
                window_end=samples[-1].timestamp,
                evidence=[
                    build_evidence(
                        "cpu_utilization",
                        result,
                        threshold,
                        "%",
                    ),
                    DiagnosticEvidence(
                        metric="peak_cpu_utilization",
                        observed_value=result.maximum,
                        unit="%",
                        sample_count=result.sample_count,
                    ),
                ],
                limitations=[
                    "High CPU utilization can represent useful work.",
                    "Utilization alone does not prove poor performance.",
                ],
            )
        ]

    return []


def detect_memory_pressure(
    samples: list[TelemetrySnapshot],
    config: DiagnosticConfig,
) -> list[DiagnosticFinding]:
    utilization = [sample.memory.utilization_percent for sample in samples]

    available = [sample.memory.available_bytes / MIB for sample in samples]

    warning = evaluate_sustained(
        utilization,
        config.memory_warning,
        config.minimum_samples,
        config.sustained_fraction,
    )

    critical = evaluate_sustained(
        utilization,
        config.memory_critical,
        config.minimum_samples,
        config.sustained_fraction,
    )

    low_available = evaluate_sustained(
        available,
        config.available_memory_warning_mib,
        config.minimum_samples,
        config.sustained_fraction,
        direction="below",
    )

    evidence: list[DiagnosticEvidence] = []

    severity: Severity = "warning"

    if critical is not None and critical.sustained:
        severity = "critical"

        evidence.append(
            build_evidence(
                "memory_utilization",
                critical,
                config.memory_critical,
                "%",
            )
        )

    elif warning is not None and warning.sustained:
        evidence.append(
            build_evidence(
                "memory_utilization",
                warning,
                config.memory_warning,
                "%",
            )
        )

    if low_available is not None and low_available.sustained:
        evidence.append(
            build_evidence(
                "available_memory",
                low_available,
                config.available_memory_warning_mib,
                "MiB",
            )
        )

    if not evidence:
        return []

    return [
        DiagnosticFinding(
            code="MEMORY_PRESSURE",
            category="memory",
            severity=severity,
            title="Sustained memory pressure",
            description=(
                "Memory utilization or available physical memory "
                "crossed the configured pressure threshold."
            ),
            window_start=samples[0].timestamp,
            window_end=samples[-1].timestamp,
            evidence=evidence,
            limitations=[
                "Memory utilization does not establish paging activity.",
                "A memory leak cannot be inferred from this window alone.",
            ],
        )
    ]
