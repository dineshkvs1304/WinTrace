import argparse
import time
from datetime import UTC, datetime

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.reports.analytics_report import (
    export_analytics_report,
    format_analytics_report,
)


def collect_samples(
    collector: SystemCollector,
    count: int,
    interval: float,
    stage: str,
) -> list[TelemetrySnapshot]:
    snapshots: list[TelemetrySnapshot] = []

    for index in range(count):
        time.sleep(interval)

        snapshot = collector.collect()

        snapshots.append(snapshot)

        print(
            f"{stage} {index + 1}/{count} | "
            f"CPU={snapshot.cpu.utilization_percent:.1f}% | "
            f"RAM={snapshot.memory.utilization_percent:.1f}%"
        )

    return snapshots


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze live Windows resource statistics.")

    parser.add_argument(
        "--baseline",
        type=int,
        default=30,
    )

    parser.add_argument(
        "--observations",
        type=int,
        default=20,
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
    )

    args = parser.parse_args()

    if not 20 <= args.baseline <= 300:
        parser.error("Baseline samples must be between 20 and 300")

    if not 5 <= args.observations <= 300:
        parser.error("Observations must be between 5 and 300")

    if not 0.5 <= args.interval <= 10:
        parser.error("Interval must be between 0.5 and 10")

    settings.prepare_directories()

    collector = SystemCollector()

    collector.collect()

    print("===== WINTRACE LIVE STATISTICAL ANALYSIS =====")
    print("\nCollecting baseline. Keep device activity consistent.")

    baseline = collect_samples(
        collector,
        args.baseline,
        args.interval,
        "Baseline",
    )

    print("\nBaseline complete.")
    print("Collecting observation samples...")

    observations = collect_samples(
        collector,
        args.observations,
        args.interval,
        "Observation",
    )

    report = AnalyticsEngine().analyze(
        baseline,
        observations,
    )

    print()
    print(format_analytics_report(report))

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.report_dir / f"analytics-{timestamp}.json"

    export_analytics_report(report, output)

    print(f"\nReport saved: {output}")
    print("\n===== STATISTICAL ANALYSIS FINISHED =====")


if __name__ == "__main__":
    main()
