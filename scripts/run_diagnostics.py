import argparse
import time
from datetime import UTC, datetime

from wintrace.collectors.event_models import WindowsEvent
from wintrace.collectors.events import EventCollector
from wintrace.collectors.hardware_models import PowerSnapshot
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.power import PowerCollector
from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.reports.diagnostic_report import (
    export_diagnostic_report,
    format_diagnostic_report,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze live Windows performance telemetry.")

    parser.add_argument(
        "--samples",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
    )

    parser.add_argument(
        "--include-power",
        action="store_true",
    )

    parser.add_argument(
        "--include-events",
        action="store_true",
    )

    args = parser.parse_args()

    if not 5 <= args.samples <= 120:
        parser.error("Samples must be between 5 and 120")

    if not 0.5 <= args.interval <= 10:
        parser.error("Interval must be between 0.5 and 10")

    settings.prepare_directories()

    system_collector = SystemCollector()
    process_collector = ProcessCollector()

    system_samples: list[TelemetrySnapshot] = []
    process_samples: list[ProcessSnapshot] = []
    power_samples: list[PowerSnapshot] = []
    events: list[WindowsEvent] = []

    collection_warnings: list[str] = []

    print("===== WINTRACE LIVE DIAGNOSTICS =====")
    print("Establishing collector baselines...")

    system_collector.collect()
    process_collector.collect()

    for index in range(args.samples):
        time.sleep(args.interval)

        system = system_collector.collect()

        system_samples.append(system)

        processes = process_collector.collect()

        process_samples.append(processes)

        if args.include_power and index == 0:
            power = PowerCollector().collect()
            power_samples.append(power)
            collection_warnings.extend(power.warnings)

        print(
            f"Sample {index + 1}/{args.samples} | "
            f"CPU={system.cpu.utilization_percent:.1f}% | "
            f"RAM={system.memory.utilization_percent:.1f}% | "
            f"Processes={processes.collected_processes}"
        )

    if args.include_events:
        print("Collecting recent Windows reliability events...")

        collection = EventCollector().collect(
            hours=1,
            limit_per_channel=500,
        )

        events = collection.events

        collection_warnings.extend(collection.warnings)

    config = DiagnosticConfig(
        maximum_sample_gap_seconds=max(
            10.0,
            args.interval * 3,
        )
    )

    report = DiagnosticEngine(config).analyze(
        system_samples=system_samples,
        process_samples=process_samples,
        power_samples=power_samples,
        events=events,
    )

    report.warnings.extend(collection_warnings)

    print()
    print(format_diagnostic_report(report))

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.report_dir / f"diagnostic-{timestamp}.json"

    export_diagnostic_report(report, output)

    print(f"\nReport saved: {output}")

    print("\n===== DIAGNOSTIC ANALYSIS FINISHED =====")


if __name__ == "__main__":
    main()
