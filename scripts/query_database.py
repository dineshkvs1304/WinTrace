import argparse
from datetime import UTC, datetime, timedelta

from wintrace.storage.store import TelemetryStore


def display_percent(value: float | None) -> str:
    return f"{value:.2f}%" if value is not None else "Unavailable"


def main() -> None:
    parser = argparse.ArgumentParser(description="Query historical WinTrace telemetry.")

    parser.add_argument(
        "--hours",
        type=int,
        default=24,
    )

    args = parser.parse_args()

    if not 1 <= args.hours <= 8760:
        parser.error("--hours must be between 1 and 8760")

    store = TelemetryStore()

    end = datetime.now(UTC)

    start = end - timedelta(hours=args.hours)

    history = store.system.history(
        start,
        end,
        limit=20,
    )

    aggregate = store.system.aggregate(
        start,
        end,
    )

    print("===== HISTORICAL TELEMETRY ANALYSIS =====")

    print(f"Analysis window: {args.hours} hours")

    print("\n[SYSTEM AGGREGATES]")

    print(f"Samples: {aggregate.sample_count}")

    print("Average CPU: " + display_percent(aggregate.average_cpu))

    print("Minimum CPU: " + display_percent(aggregate.minimum_cpu))

    print("Maximum CPU: " + display_percent(aggregate.maximum_cpu))

    print("Average memory: " + display_percent(aggregate.average_memory))

    print("\n[HISTORICAL SAMPLES]")

    for point in history:
        print(
            f"{point.timestamp.isoformat()} | "
            f"CPU={point.cpu_percent:.1f}% | "
            f"Memory={point.memory_percent:.1f}% | "
            f"Processes={point.process_count}"
        )

    latest = store.system.latest()

    if latest is not None:
        print("\n[LATEST SYSTEM SNAPSHOT]")

        print(f"Timestamp: {latest.timestamp}")

        print(f"CPU: {latest.cpu.utilization_percent:.1f}%")

    print("\n[STORED EVENT CATEGORIES]")

    for category, count in store.events.category_counts().items():
        print(f"{category}: {count}")

    print("\n[STORED CPU EXPERIMENTS]")

    for experiment in store.traces.recent_experiments():
        print(
            f"Workers={experiment.worker_count} | "
            f"Baseline={experiment.baseline_cpu_percent:.2f}% | "
            f"Workload={experiment.workload_cpu_percent:.2f}%"
        )

    print("\n===== HISTORICAL QUERY FINISHED =====")


if __name__ == "__main__":
    main()
