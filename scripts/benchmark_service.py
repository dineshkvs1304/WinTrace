import argparse
import json
import statistics
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import psutil

from wintrace.config import settings
from wintrace.service.config import ServiceSettings
from wintrace.service.manager import TelemetryService
from wintrace.storage.store import TelemetryStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure background service overhead.")

    parser.add_argument(
        "--duration",
        type=int,
        default=30,
    )

    args = parser.parse_args()

    if not 10 <= args.duration <= 300:
        parser.error("Duration must be between 10 and 300 seconds")

    settings.prepare_directories()

    process = psutil.Process()

    with tempfile.TemporaryDirectory(
        dir=settings.benchmark_dir,
        prefix="service-",
    ) as directory:
        store = TelemetryStore(Path(directory) / "benchmark.db")

        config = ServiceSettings(  # type: ignore[call-arg]
            _env_file=None,
            system_interval=2.0,
            process_interval=5.0,
            enable_processes=True,
            enable_power=False,
            enable_events=False,
            enable_hardware=False,
            enable_retention=False,
        )

        service = TelemetryService(
            store,
            config,
        )

        baseline_memory = process.memory_info().rss

        process.cpu_percent(None)

        cpu_samples: list[float] = []

        memory_samples: list[int] = []

        logical_cores = psutil.cpu_count(logical=True) or 1

        started = time.monotonic()

        service.start()

        try:
            for index in range(args.duration):
                cpu = process.cpu_percent(interval=1.0)

                memory = process.memory_info().rss

                cpu_samples.append(cpu / logical_cores)

                memory_samples.append(memory)

                print(
                    f"Sample {index + 1}/{args.duration} | "
                    f"CPU={cpu / logical_cores:.2f}% | "
                    f"RSS={memory / 1024**2:.2f} MiB"
                )

        finally:
            unfinished = service.stop()

        if unfinished:
            raise RuntimeError(f"Workers still active: {unfinished}")

        health = service.health()

        stats = store.maintenance.statistics()

        result = {
            "timestamp": datetime.now(UTC).isoformat(),
            "duration_seconds": time.monotonic() - started,
            "enabled_collectors": [
                "system",
                "processes",
            ],
            "logical_cores": logical_cores,
            "average_machine_normalized_cpu_percent": (statistics.mean(cpu_samples)),
            "peak_machine_normalized_cpu_percent": (max(cpu_samples)),
            "baseline_rss_mib": (baseline_memory / 1024**2),
            "average_rss_mib": (statistics.mean(memory_samples) / 1024**2),
            "peak_rss_mib": (max(memory_samples) / 1024**2),
            "total_records_written": (health.total_records_written),
            "database_size_bytes": (stats.database_size_bytes),
            "failed_runs": sum(worker.failed_runs for worker in health.workers),
            "worker_health": [worker.model_dump(mode="json") for worker in health.workers],
            "integrity_check": (store.database.integrity_check()),
        }

        output = settings.benchmark_dir / "service-benchmark.json"

        output.write_text(
            json.dumps(result, indent=2),
            encoding="utf-8",
        )

        print("\n===== SERVICE BENCHMARK RESULTS =====")

        print(json.dumps(result, indent=2))

        print(f"\nReport: {output}")

    print("\n===== SERVICE BENCHMARK FINISHED =====")


if __name__ == "__main__":
    main()
