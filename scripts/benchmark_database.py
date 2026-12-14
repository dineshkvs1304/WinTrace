import argparse
import json
import statistics
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.storage.store import TelemetryStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark WinTrace SQLite storage.")

    parser.add_argument(
        "--records",
        type=int,
        default=10000,
    )

    args = parser.parse_args()

    if not 100 <= args.records <= 50000:
        parser.error("--records must be between 100 and 50000")

    settings.prepare_directories()

    collector = SystemCollector()

    collector.collect()

    time.sleep(1)

    template = collector.collect()

    start = datetime.now(UTC)

    snapshots = [
        template.model_copy(update={"timestamp": start + timedelta(seconds=index)})
        for index in range(args.records)
    ]

    with tempfile.TemporaryDirectory(
        dir=settings.benchmark_dir,
        prefix="sqlite-",
    ) as directory:
        root = Path(directory)

        store = TelemetryStore(root / "benchmark.db")

        started = time.perf_counter()

        inserted = store.system.insert_many(snapshots)

        insertion_seconds = time.perf_counter() - started

        end = start + timedelta(seconds=args.records)

        query_times: list[float] = []

        for _ in range(20):
            started = time.perf_counter()

            history = store.system.history(
                start,
                end,
                limit=1000,
            )

            query_times.append((time.perf_counter() - started) * 1000)

        started = time.perf_counter()

        aggregate = store.system.aggregate(
            start,
            end,
        )

        aggregate_ms = (time.perf_counter() - started) * 1000

        single_store = TelemetryStore(root / "single.db")

        single_count = min(100, args.records)

        started = time.perf_counter()

        for snapshot in snapshots[:single_count]:
            single_store.system.insert(snapshot)

        single_seconds = time.perf_counter() - started

        batch_store = TelemetryStore(root / "small-batch.db")

        started = time.perf_counter()

        batch_store.system.insert_many(snapshots[:single_count])

        batch_seconds = time.perf_counter() - started

        speedup = single_seconds / batch_seconds if batch_seconds > 0 else None

        stats = store.maintenance.statistics()

        integrity = store.database.integrity_check()

        result = {
            "timestamp": datetime.now(UTC).isoformat(),
            "synthetic_records": True,
            "records_inserted": inserted,
            "insertion_seconds": insertion_seconds,
            "records_per_second": (inserted / insertion_seconds if insertion_seconds > 0 else None),
            "history_rows": len(history),
            "median_query_ms": statistics.median(query_times),
            "maximum_query_ms": max(query_times),
            "aggregate_ms": aggregate_ms,
            "aggregate_sample_count": aggregate.sample_count,
            "comparison_records": single_count,
            "single_insert_seconds": single_seconds,
            "batch_insert_seconds": batch_seconds,
            "batch_speedup": speedup,
            "database_size_bytes": stats.database_size_bytes,
            "integrity_check": integrity,
        }

        print("===== SQLITE PERFORMANCE BENCHMARK =====")

        print(json.dumps(result, indent=2))

        if not integrity:
            raise SystemExit("Benchmark database integrity failed")

        if aggregate.sample_count != args.records:
            raise SystemExit("Unexpected benchmark record count")

        output = settings.benchmark_dir / "sqlite-benchmark.json"

        output.write_text(
            json.dumps(result, indent=2),
            encoding="utf-8",
        )

        print(f"\nBenchmark report: {output}")

    print("\n===== DATABASE BENCHMARK FINISHED =====")


if __name__ == "__main__":
    main()
