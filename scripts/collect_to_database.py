import argparse
import time

from wintrace.collectors.events import EventCollector
from wintrace.collectors.hardware import HardwareCollector
from wintrace.collectors.power import PowerCollector
from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.storage.store import TelemetryStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect Windows telemetry into SQLite.")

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
        "--include-device",
        action="store_true",
    )

    parser.add_argument(
        "--include-events",
        action="store_true",
    )

    args = parser.parse_args()

    if not 1 <= args.samples <= 1000:
        parser.error("--samples must be between 1 and 1000")

    if not 0.5 <= args.interval <= 60:
        parser.error("--interval must be between 0.5 and 60")

    store = TelemetryStore()

    system = SystemCollector()
    processes = ProcessCollector()

    system.collect()
    processes.collect()

    print("===== TELEMETRY DATABASE COLLECTION =====")

    for index in range(args.samples):
        time.sleep(args.interval)

        snapshot = system.collect()

        process_snapshot = processes.collect()

        row_id = store.system.insert(snapshot)

        store.devices.insert_processes(process_snapshot)

        print(
            f"Sample {index + 1}/{args.samples} | "
            f"ID={row_id} | "
            f"CPU={snapshot.cpu.utilization_percent:.1f}% | "
            f"Memory={snapshot.memory.utilization_percent:.1f}% | "
            f"Processes={process_snapshot.collected_processes}"
        )

    if args.include_device:
        print("\nCollecting hardware inventory...")

        hardware = HardwareCollector().collect()

        store.devices.insert_hardware(hardware)

        print("Hardware inventory stored.")

        print("Collecting battery and power information...")

        power = PowerCollector().collect()

        store.devices.insert_power(power)

        print("Power information stored.")

    if args.include_events:
        print("\nCollecting Windows reliability events...")

        collection = EventCollector().collect(
            hours=24,
            limit_per_channel=1000,
        )

        inserted = store.events.insert_many(collection.events)

        print(f"Events collected: {len(collection.events)}")
        print(f"New events stored: {inserted}")

        for warning in collection.warnings:
            print(f"Warning: {warning}")

    statistics = store.maintenance.statistics()

    print("\n[DATABASE RECORDS]")

    for table, count in statistics.table_counts.items():
        print(f"{table}: {count}")

    print(f"\nTotal records: {statistics.total_records}")

    print("\n===== TELEMETRY COLLECTION FINISHED =====")


if __name__ == "__main__":
    main()
