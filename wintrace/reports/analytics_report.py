from pathlib import Path

from wintrace.analytics.models import AnalyticsReport


def export_analytics_report(
    report: AnalyticsReport,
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


def format_analytics_report(
    report: AnalyticsReport,
) -> str:
    lines = [
        "===== WINTRACE STATISTICAL ANALYSIS =====",
        "",
        f"Metrics examined: {report.metrics_examined}",
        f"Valid baselines: {report.metrics_with_baselines}",
        f"Anomalous observations: {report.total_anomalies}",
        f"Analysis duration: {report.analysis_duration_ms:.3f} ms",
    ]

    for analysis in report.analyses:
        lines.extend(
            [
                "",
                f"Metric: {analysis.metric}",
                f"Unit: {analysis.unit}",
                f"Observations: {analysis.observations_examined}",
                f"Trend: {analysis.trend.direction}",
            ]
        )

        if analysis.baseline is not None:
            baseline = analysis.baseline

            summary = baseline.statistics

            lines.extend(
                [
                    f"Baseline samples: {summary.sample_count}",
                    f"Baseline mean: {summary.mean:.3f}",
                    f"Baseline median: {summary.median:.3f}",
                    f"Standard deviation: {summary.standard_deviation:.3f}",
                    f"P95: {summary.p95:.3f}",
                    f"P99: {summary.p99:.3f}",
                    f"Z-score upper bound: {baseline.z_upper:.3f}",
                    f"IQR upper bound: {baseline.iqr_upper:.3f}",
                ]
            )

        lines.append(f"Anomalies: {len(analysis.anomalies)}")

        for anomaly in analysis.anomalies[:10]:
            methods = ", ".join(anomaly.methods)

            lines.append(
                f"  {anomaly.timestamp.isoformat()} | "
                f"{anomaly.observed_value:.3f} {anomaly.unit} | "
                f"{anomaly.direction} | {methods}"
            )

        for warning in analysis.warnings:
            lines.append(f"  Note: {warning}")

    for warning in report.warnings:
        lines.append(f"Warning: {warning}")

    return "\n".join(lines)
