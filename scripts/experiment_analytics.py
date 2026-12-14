import argparse
from datetime import UTC, datetime

from scripts.run_analytics import collect_samples
from wintrace.analytics.engine import AnalyticsEngine
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.reports.analytics_report import (
    export_analytics_report,
    format_analytics_report,
)
from wintrace.tracing.workload import CpuWorkload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a controlled CPU anomaly experiment.")

    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        choices=[1, 2, 3, 4],
    )

    args = parser.parse_args()

    settings.prepare_directories()

    collector = SystemCollector()

    collector.collect()

    print("===== CONTROLLED ANOMALY EXPERIMENT =====")

    print("\nStage 1: Baseline collection")

    baseline = collect_samples(
        collector,
        count=30,
        interval=1.0,
        stage="Baseline",
    )

    print("\nStage 2: Controlled CPU workload")

    workload = CpuWorkload(
        workers=args.workers,
        duration=15,
    )

    workload.start()

    try:
        active = collect_samples(
            collector,
            count=10,
            interval=1.0,
            stage="Workload",
        )

    finally:
        workload.stop()

    print("\nStage 3: Recovery collection")

    recovery = collect_samples(
        collector,
        count=10,
        interval=1.0,
        stage="Recovery",
    )

    report = AnalyticsEngine().analyze(
        baseline,
        active + recovery,
    )

    print()
    print(format_analytics_report(report))

    cpu = next(analysis for analysis in report.analyses if analysis.metric == "cpu_utilization")

    active_timestamps = {sample.timestamp for sample in active}

    active_anomalies = sum(anomaly.timestamp in active_timestamps for anomaly in cpu.anomalies)

    print("\n===== EXPERIMENT SUMMARY =====")
    print(f"CPU workload workers: {args.workers}")
    print(f"Baseline samples: {len(baseline)}")
    print(f"Workload samples: {len(active)}")
    print(f"Recovery samples: {len(recovery)}")
    print(f"CPU anomalies during workload: {active_anomalies}")
    print(f"Total CPU anomalies: {len(cpu.anomalies)}")

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.report_dir / f"analytics-experiment-{timestamp}.json"

    export_analytics_report(report, output)

    print(f"\nReport saved: {output}")
    print("\n===== EXPERIMENT FINISHED =====")


if __name__ == "__main__":
    main()
