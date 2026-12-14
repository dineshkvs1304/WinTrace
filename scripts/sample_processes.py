import argparse
import time

from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.collectors.processes import ProcessCollector
from wintrace.diagnostics.process_ranking import rank_processes


def format_number(
    value: float | int | None,
    divisor: float = 1.0,
) -> str:
    if value is None:
        return "N/A"

    return f"{value / divisor:.2f}"


def print_snapshot(
    snapshot: ProcessSnapshot,
    limit: int,
) -> None:
    print("\n" + "=" * 76)
    print("WINTRACE PROCESS MONITOR")
    print("=" * 76)

    print(f"Timestamp: {snapshot.timestamp.isoformat()}")
    print(f"Collection time: {snapshot.collection_duration_ms:.2f} ms")

    print(f"Discovered processes: {snapshot.discovered_processes}")
    print(f"Collected processes: {snapshot.collected_processes}")
    print(f"Inaccessible processes: {snapshot.inaccessible_processes}")
    print(f"Vanished processes: {snapshot.vanished_processes}")

    print("\n[TOP CPU CONSUMERS]")
    print(f"{'PID':>7} {'PROCESS':<30} {'CPU %':>10} {'RAM MiB':>12}")

    for process in rank_processes(
        snapshot.processes,
        "cpu",
        limit,
    ):
        print(
            f"{process.pid:>7} "
            f"{process.name[:30]:<30} "
            f"{format_number(process.cpu_percent):>10} "
            f"{format_number(process.memory_bytes, 1024**2):>12}"
        )

    print("\n[TOP MEMORY CONSUMERS]")
    print(f"{'PID':>7} {'PROCESS':<30} {'RAM MiB':>12} {'RAM %':>10}")

    for process in rank_processes(
        snapshot.processes,
        "memory",
        limit,
    ):
        print(
            f"{process.pid:>7} "
            f"{process.name[:30]:<30} "
            f"{format_number(process.memory_bytes, 1024**2):>12} "
            f"{format_number(process.memory_percent):>10}"
        )

    print("\n[TOP PROCESS I/O CONSUMERS]")
    print(f"{'PID':>7} {'PROCESS':<30} {'READ KiB/s':>12} {'WRITE KiB/s':>12}")

    for process in rank_processes(
        snapshot.processes,
        "io",
        limit,
    ):
        print(
            f"{process.pid:>7} "
            f"{process.name[:30]:<30} "
            f"{format_number(process.read_bytes_per_second, 1024):>12} "
            f"{format_number(process.write_bytes_per_second, 1024):>12}"
        )

    print("\n[PROCESS LIFECYCLE]")

    print(f"Started: {len(snapshot.started_processes)}")
    print(f"Exited: {len(snapshot.exited_processes)}")

    for identity in snapshot.started_processes:
        print(f"+ {identity.pid}: {identity.name}")

    for identity in snapshot.exited_processes:
        print(f"- {identity.pid}: {identity.name}")

    if snapshot.warnings:
        print("\n[WARNINGS]")

        for warning in snapshot.warnings:
            print(warning)

    print("=" * 76)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect running Windows processes.")

    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.samples < 1:
        parser.error("--samples must be positive")

    if args.interval < 0.5:
        parser.error("--interval must be at least 0.5 seconds")

    if args.limit < 1:
        parser.error("--limit must be positive")

    collector = ProcessCollector()

    collector.collect()

    try:
        for _ in range(args.samples):
            time.sleep(args.interval)

            snapshot = collector.collect()

            if args.json:
                print(snapshot.model_dump_json())
            else:
                print_snapshot(snapshot, args.limit)

    except KeyboardInterrupt:
        if not args.json:
            print("\nProcess monitoring stopped.")


if __name__ == "__main__":
    main()
