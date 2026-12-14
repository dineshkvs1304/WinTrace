import argparse
from datetime import UTC, datetime

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.scenarios import (
    make_baseline_and_observations,
)
from wintrace.benchmarking.models import (
    BenchmarkConfig,
    BenchmarkResult,
)
from wintrace.benchmarking.runner import BenchmarkRunner
from wintrace.collectors.native import NativeCollector
from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.reports.benchmark_report import (
    export_benchmark_report,
    format_benchmark,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark WinTrace components.")

    parser.add_argument(
        "--iterations",
        type=int,
        default=20,
    )

    args = parser.parse_args()

    if not 2 <= args.iterations <= 100:
        parser.error("Iterations must be between 2 and 100")

    settings.prepare_directories()

    config = BenchmarkConfig(
        warmup_iterations=3,
        iterations=args.iterations,
    )

    runner = BenchmarkRunner(config)

    results: list[BenchmarkResult] = []

    system = SystemCollector()
    processes = ProcessCollector()
    native = NativeCollector()

    print("===== WINTRACE COMPONENT BENCHMARK =====")

    print("\nBenchmarking system collector...")

    results.append(
        runner.run(
            "system_collector",
            system.collect,
        )
    )

    print("\nBenchmarking process collector...")

    results.append(
        runner.run(
            "process_collector",
            processes.collect,
        )
    )

    if native.is_available():
        print("\nBenchmarking native C++ collector...")

        results.append(
            runner.run(
                "native_collector",
                native.collect,
            )
        )

    else:
        print("\nNative collector unavailable. Skipping.")

    baseline_values = [float(18 + index % 5) for index in range(1000)]

    observations = [80.0 if index % 10 == 0 else float(18 + index % 5) for index in range(1000)]

    baseline, observation = make_baseline_and_observations(
        observations,
        baseline_values,
    )

    engine = AnalyticsEngine()

    analytics_runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=3,
            iterations=args.iterations,
            operations_per_iteration=1000,
        )
    )

    print("\nBenchmarking statistical engine...")

    results.append(
        analytics_runner.run(
            "statistical_engine_1000",
            lambda: engine.analyze_metric(
                baseline,
                observation,
            ),
        )
    )

    for result in results:
        print()
        print(format_benchmark(result))

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.benchmark_dir / f"components-{timestamp}.json"

    export_benchmark_report(results, output)

    print(f"\nReport saved: {output}")
    print("\n===== COMPONENT BENCHMARK FINISHED =====")


if __name__ == "__main__":
    main()
