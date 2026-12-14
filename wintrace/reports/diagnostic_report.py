from pathlib import Path

from wintrace.diagnostics.models import DiagnosticReport


def export_diagnostic_report(
    report: DiagnosticReport,
    path: Path,
) -> Path:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        report.model_dump_json(indent=2),
        encoding="utf-8",
    )

    return path


def format_diagnostic_report(
    report: DiagnosticReport,
) -> str:
    lines = [
        "===== WINTRACE DIAGNOSTIC REPORT =====",
        "",
        f"Observation duration: {report.duration_seconds:.2f}s",
        f"System samples: {report.system_samples}",
        f"Process samples: {report.process_samples}",
        f"Power samples: {report.power_samples}",
        f"Events examined: {report.events_examined}",
        f"Sufficient system data: {report.sufficient_system_data}",
        f"Analysis duration: {report.analysis_duration_ms:.3f}ms",
        f"Overall severity: {report.overall_severity.upper()}",
        "",
        f"Critical findings: {report.critical_count}",
        f"Warnings: {report.warning_count}",
        f"Informational findings: {report.information_count}",
    ]

    if not report.findings:
        lines.extend(
            [
                "",
                "No configured diagnostic rules were triggered.",
            ]
        )

    for index, finding in enumerate(report.findings, start=1):
        lines.extend(
            [
                "",
                f"[{index}] {finding.severity.upper()}",
                f"Code: {finding.code}",
                finding.title,
                finding.description,
                "",
                "Evidence:",
            ]
        )

        for evidence in finding.evidence:
            lines.append(f"  {evidence.metric}: {evidence.observed_value:.3f} {evidence.unit}")

            if evidence.threshold is not None:
                lines.append(f"    Threshold: {evidence.threshold} {evidence.unit}")

            if evidence.matching_samples is not None:
                lines.append(
                    f"    Matching samples: {evidence.matching_samples}/{evidence.sample_count}"
                )

        if finding.related_processes:
            lines.append("Related processes:")

            for process in finding.related_processes:
                lines.append(
                    f"  {process.name} (PID {process.pid}) | "
                    f"{process.metric}: "
                    f"{process.observed_value:.2f} {process.unit}"
                )

        if finding.related_events:
            lines.append("Related Windows events:")

            for event in finding.related_events:
                lines.append(f"  {event.provider} | Event {event.event_id} | {event.category}")

        for limitation in finding.limitations:
            lines.append(f"  Note: {limitation}")

    if report.warnings:
        lines.append("")
        lines.append("Data quality warnings:")

        lines.extend(f"  - {warning}" for warning in report.warnings)

    return "\n".join(lines)
