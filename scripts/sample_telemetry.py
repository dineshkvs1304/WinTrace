import argparse
import time

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.system import SystemCollector


def gib(value: int) -> float:
    return value / 1024**3


def kib(value: float) -> float:
    return value / 1024


def print_snapshot(snapshot: TelemetrySnapshot) -> None:
    cpu = snapshot.cpu
    memory = snapshot.memory

    print("\n" + "=" * 60)
    print("WINTRACE SYSTEM TELEMETRY")
    print("=" * 60)

    print(f"Timestamp: {snapshot.timestamp.isoformat()}")
    print(f"Collection time: {snapshot.collection_duration_ms:.2f} ms")

    if snapshot.rate_interval_seconds is not None:
        print(f"Sample interval: {snapshot.rate_interval_seconds:.2f} seconds")

    print("\n[CPU]")
    print(f"Overall utilization: {cpu.utilization_percent:.1f}%")
    print(f"Physical cores: {cpu.physical_cores}")
    print(f"Logical cores: {cpu.logical_cores}")

    for index, usage in enumerate(cpu.per_core_percent):
        print(f"Core {index}: {usage:.1f}%")

    if cpu.current_frequency_mhz is not None:
        print(f"Frequency: {cpu.current_frequency_mhz:.0f} MHz")

    print("\n[MEMORY]")
    print(f"Total: {gib(memory.total_bytes):.2f} GiB")
    print(f"Used: {gib(memory.used_bytes):.2f} GiB")
    print(f"Available: {gib(memory.available_bytes):.2f} GiB")
    print(f"Utilization: {memory.utilization_percent:.1f}%")
    print(f"Swap utilization: {memory.swap_percent:.1f}%")

    print("\n[DISK PARTITIONS]")

    for disk in snapshot.disks:
        print(
            f"{disk.mountpoint} | {disk.filesystem} | "
            f"{gib(disk.used_bytes):.2f}/"
            f"{gib(disk.total_bytes):.2f} GiB | "
            f"{disk.utilization_percent:.1f}% used"
        )

    print("\n[DISK I/O]")

    if snapshot.disk_io is not None:
        disk_io = snapshot.disk_io

        print(f"Read: {kib(disk_io.read_bytes_per_second):.2f} KiB/s")
        print(f"Write: {kib(disk_io.write_bytes_per_second):.2f} KiB/s")
        print(f"Read operations: {disk_io.reads_per_second:.2f}/s")
        print(f"Write operations: {disk_io.writes_per_second:.2f}/s")

    else:
        print("Rate unavailable; waiting for another sample.")

    print("\n[NETWORK]")

    if snapshot.network is not None:
        network = snapshot.network

        print(f"Upload: {kib(network.sent_bytes_per_second):.2f} KiB/s")
        print(f"Download: {kib(network.received_bytes_per_second):.2f} KiB/s")
        print(f"Packets sent: {network.sent_packets_per_second:.2f}/s")
        print(f"Packets received: {network.received_packets_per_second:.2f}/s")

    else:
        print("Rate unavailable; waiting for another sample.")

    print("\n[SYSTEM]")
    print(f"Uptime: {snapshot.system.uptime_seconds / 3600:.2f} hours")
    print(f"Running processes: {snapshot.system.process_count}")

    if snapshot.warnings:
        print("\n[WARNINGS]")

        for warning in snapshot.warnings:
            print(f"- {warning}")

    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sample Windows system telemetry.")

    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.samples < 1:
        parser.error("--samples must be at least 1")

    if args.interval < 0.5:
        parser.error("--interval must be at least 0.5 seconds")

    collector = SystemCollector()

    # Prime the rate counters before displaying the first sample.
    collector.collect()

    try:
        for _ in range(args.samples):
            time.sleep(args.interval)

            snapshot = collector.collect()

            if args.json:
                print(snapshot.model_dump_json())
            else:
                print_snapshot(snapshot)

    except KeyboardInterrupt:
        print("\nSampling stopped.")


if __name__ == "__main__":
    main()
