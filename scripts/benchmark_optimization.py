import argparse
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from wintrace.benchmarking.comparison import compare_benchmarks
from wintrace.benchmarking.models import BenchmarkConfig
from wintrace.benchmarking.runner import BenchmarkRunner
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.reports.benchmark_report import (
    export_benchmark_report,
    format_benchmark,
    format_comparison,
)
from wintrace.storage.store import TelemetryStore


class DatabaseWorkload:
    def __init__(
        self,
        directory: Path,
        snapshots: list[TelemetrySnapshot],
        batch: bool,
    ) -> None:
        self.directory = directory
        self.snapshots = snapshots
        self.batch = batch
        self.store: TelemetryStore | None = None
        self.database_path: Path | None = None
        self.sequence = 0

    def setup(self) -> None:
        self.sequence += 1

        self.database_path = self.directory / f"benchmark-{self.sequence}.db"

        self.store = TelemetryStore(self.database_path)

    def run(self) -> int:
        if self.store is None:
            raise RuntimeError("Benchmark database is not initialized")

        if self.batch:
            return self.store.system.insert_many(self.snapshots)

        for snapshot in self.snapshots:
            self.store.system.insert(snapshot)

        return len(self.snapshots)

    def cleanup(self) -> None:
        try:
            if self.store is not None:
                count = self.store.system.count()

                if count != len(self.snapshots):
                    raise RuntimeError(f"Expected {len(self.snapshots)} records, got {count}")

        finally:
            self.store = None

            if self.database_path is not None:
                for suffix in ("", "-wal", "-shm"):
                    path = Path(str(self.database_path) + suffix)

                    path.unlink(missing_ok=True)

            self.database_path = None


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare individual and batch database insertion.")

    parser.add_argument(
        "--records",
        type=int,
        default=500,
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=10,
    )

    args = parser.parse_args()

    if not 10 <= args.records <= 5000:
        parser.error("Records must be between 10 and 5000")

    if not 2 <= args.iterations <= 50:
        parser.error("Iterations must be between 2 and 50")

    settings.prepare_directories()

    template = SystemCollector().collect()

    start = datetime.now(UTC)

    snapshots = [
        template.model_copy(
            deep=True,
            update={"timestamp": start + timedelta(seconds=index)},
        )
        for index in range(args.records)
    ]

    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=2,
            iterations=args.iterations,
            operations_per_iteration=args.records,
        )
    )

    print("===== DATABASE OPTIMIZATION EXPERIMENT =====")
    print(f"Records per iteration: {args.records}")
    print(f"Measured iterations: {args.iterations}")

    with tempfile.TemporaryDirectory(dir=settings.benchmark_dir) as temporary:
        directory = Path(temporary)

        individual_dir = directory / "individual"
        batch_dir = directory / "batch"

        individual_dir.mkdir()
        batch_dir.mkdir()

        individual = DatabaseWorkload(
            individual_dir,
            snapshots,
            batch=False,
        )

        batch = DatabaseWorkload(
            batch_dir,
            snapshots,
            batch=True,
        )

        print("\nMeasuring individual inserts...")

        baseline = runner.run(
            "individual_inserts",
            individual.run,
            setup=individual.setup,
            cleanup=individual.cleanup,
        )

        print("\nMeasuring batch inserts...")

        candidate = runner.run(
            "batch_inserts",
            batch.run,
            setup=batch.setup,
            cleanup=batch.cleanup,
        )

    comparison = compare_benchmarks(
        baseline,
        candidate,
    )

    print()
    print(format_benchmark(baseline))

    print()
    print(format_benchmark(candidate))

    print("\n===== PERFORMANCE COMPARISON =====")
    print(format_comparison(comparison))

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.benchmark_dir / f"database-optimization-{timestamp}.json"

    export_benchmark_report(
        [baseline, candidate],
        output,
        [comparison],
    )

    print(f"\nReport saved: {output}")
    print("\n===== OPTIMIZATION EXPERIMENT FINISHED =====")


if __name__ == "__main__":
    main()
