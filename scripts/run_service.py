import argparse
import time
from pathlib import Path

from wintrace.config import settings
from wintrace.logging_setup import configure_logging
from wintrace.service.config import ServiceSettings
from wintrace.service.manager import TelemetryService
from wintrace.service.models import ServiceHealth


def print_health(
    health: ServiceHealth,
) -> None:
    print("\n===== SERVICE HEALTH =====")

    print(f"State: {health.state}")

    print(f"Uptime: {health.uptime_seconds:.1f}s")

    print(f"Active workers: {health.active_workers}/{health.total_workers}")

    print(f"Healthy workers: {health.healthy_workers}")

    print(f"Degraded workers: {health.degraded_workers}")

    print(f"Records written: {health.total_records_written}")

    for worker in health.workers:
        print(
            f"{worker.name:12} | "
            f"{worker.state:9} | "
            f"runs={worker.total_runs} | "
            f"success={worker.successful_runs} | "
            f"failed={worker.failed_runs} | "
            f"records={worker.records_written}"
        )

        if worker.last_error:
            print(f"  Error: {worker.last_error}")


def save_health(
    health: ServiceHealth,
    path: Path,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        health.model_dump_json(indent=2),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the WinTrace telemetry service.")

    parser.add_argument(
        "--duration",
        type=float,
        default=60,
    )

    parser.add_argument(
        "--status-interval",
        type=float,
        default=10,
    )

    parser.add_argument(
        "--continuous",
        action="store_true",
    )

    parser.add_argument(
        "--system-only",
        action="store_true",
    )

    parser.add_argument(
        "--enable-retention",
        action="store_true",
    )

    args = parser.parse_args()

    if args.duration <= 0:
        parser.error("Duration must be positive")

    if args.status_interval <= 0:
        parser.error("Status interval must be positive")

    configure_logging()

    config = ServiceSettings()

    if args.system_only:
        config.enable_processes = False
        config.enable_power = False
        config.enable_events = False
        config.enable_hardware = False

    config.enable_retention = config.enable_retention and args.enable_retention

    service = TelemetryService(config=config)

    before = service.store.maintenance.statistics()

    print("===== WINTRACE BACKGROUND SERVICE =====")

    print("Press Ctrl+C to stop safely.")

    started = time.monotonic()

    next_status = started + args.status_interval

    service.start()

    try:
        while True:
            now = time.monotonic()

            if not args.continuous and (now - started >= args.duration):
                break

            if now >= next_status:
                print_health(service.health())

                next_status = now + args.status_interval

            time.sleep(0.2)

    except KeyboardInterrupt:
        print("\nShutdown requested.")

    finally:
        print("\nStopping background workers...")

        unfinished = service.stop()

        health = service.health()

        print_health(health)

        after = service.store.maintenance.statistics()

        print("\n[DATABASE CHANGES]")

        for table, count in after.table_counts.items():
            previous = before.table_counts[table]

            print(f"{table}: {previous} -> {count}")

        output = settings.report_dir / "service-health.json"

        save_health(health, output)

        print(f"\nHealth report: {output}")

        if unfinished:
            raise SystemExit("Shutdown incomplete: " + ", ".join(unfinished))

    print("\n===== SERVICE STOPPED SUCCESSFULLY =====")


if __name__ == "__main__":
    main()
