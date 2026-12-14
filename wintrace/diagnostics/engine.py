import time
from datetime import UTC, datetime

from wintrace.collectors.event_models import WindowsEvent
from wintrace.collectors.hardware_models import PowerSnapshot
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.diagnostics.attribution import attribute_processes
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.correlation import (
    correlate_events,
    detect_reliability_conditions,
)
from wintrace.diagnostics.models import (
    DiagnosticFinding,
    DiagnosticReport,
    Severity,
)
from wintrace.diagnostics.power_rules import detect_power_conditions
from wintrace.diagnostics.resource_rules import (
    detect_cpu_pressure,
    detect_memory_pressure,
)
from wintrace.diagnostics.storage_rules import (
    detect_disk_activity,
    detect_storage_pressure,
)

SEVERITY_ORDER = {
    "critical": 0,
    "warning": 1,
    "information": 2,
}


class DiagnosticEngine:
    def __init__(
        self,
        config: DiagnosticConfig | None = None,
    ) -> None:
        self.config = config or DiagnosticConfig()

    def analyze(
        self,
        system_samples: list[TelemetrySnapshot],
        process_samples: list[ProcessSnapshot] | None = None,
        power_samples: list[PowerSnapshot] | None = None,
        events: list[WindowsEvent] | None = None,
    ) -> DiagnosticReport:
        started = time.perf_counter()

        now = datetime.now(UTC)

        processes = process_samples or []
        powers = power_samples or []
        windows_events = events or []

        warnings: list[str] = []

        findings: list[DiagnosticFinding] = []

        unique = {sample.timestamp: sample for sample in system_samples}

        samples = sorted(
            unique.values(),
            key=lambda sample: sample.timestamp,
        )

        if len(samples) != len(system_samples):
            warnings.append("Duplicate system timestamps were removed.")

        start = samples[0].timestamp if samples else now
        end = samples[-1].timestamp if samples else now

        duration = (end - start).total_seconds()

        sufficient = (
            len(samples) >= self.config.minimum_samples
            and duration >= self.config.minimum_duration_seconds
        )

        gaps = [
            (right.timestamp - left.timestamp).total_seconds()
            for left, right in zip(samples, samples[1:], strict=False)
        ]

        if gaps and max(gaps) > self.config.maximum_sample_gap_seconds:
            sufficient = False

            warnings.append("System sample gaps exceeded the configured limit.")

        if sufficient:
            findings.extend(detect_cpu_pressure(samples, self.config))

            findings.extend(detect_memory_pressure(samples, self.config))

            findings.extend(detect_storage_pressure(samples, self.config))

            findings.extend(detect_disk_activity(samples, self.config))

        else:
            warnings.append(
                "Insufficient continuous system telemetry for sustained resource diagnostics."
            )

        if not processes:
            warnings.append("Process telemetry was not supplied.")

        if not powers:
            warnings.append("Power telemetry was not supplied.")

        if samples:
            matching_powers = [power for power in powers if start <= power.timestamp <= end]

            findings.extend(
                detect_power_conditions(
                    matching_powers,
                    self.config,
                )
            )

            findings.extend(
                detect_reliability_conditions(
                    windows_events,
                    start,
                    end,
                )
            )

        for finding in findings:
            finding.related_processes = attribute_processes(
                finding,
                processes,
                self.config,
            )

            if finding.related_processes:
                finding.limitations.append(
                    "Related processes are observed contributors, not confirmed root causes."
                )

            if finding.category != "reliability":
                finding.related_events = correlate_events(
                    finding,
                    windows_events,
                    self.config,
                )

            if finding.related_events:
                finding.limitations.append("Related events establish timing, not causation.")

        findings.sort(
            key=lambda finding: (
                SEVERITY_ORDER[finding.severity],
                finding.code,
                finding.title,
            )
        )

        critical = sum(finding.severity == "critical" for finding in findings)

        warning = sum(finding.severity == "warning" for finding in findings)

        information = sum(finding.severity == "information" for finding in findings)

        overall: Severity = "information"

        if critical:
            overall = "critical"
        elif warning:
            overall = "warning"

        return DiagnosticReport(
            timestamp=now,
            window_start=start,
            window_end=end,
            duration_seconds=duration,
            analysis_duration_ms=(time.perf_counter() - started) * 1000,
            system_samples=len(samples),
            process_samples=len(processes),
            power_samples=len(powers),
            events_examined=len(windows_events),
            sufficient_system_data=sufficient,
            overall_severity=overall,
            critical_count=critical,
            warning_count=warning,
            information_count=information,
            findings=findings,
            warnings=warnings,
        )
