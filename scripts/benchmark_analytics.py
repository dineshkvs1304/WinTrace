import argparse
import json
import statistics
import time
from datetime import UTC, datetime

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.scenarios import (
    make_baseline_and_observations,
)
from wintrace.config import settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark statistical analysis performance.")

    parser.add_argument(
        "--samples",
        type=int,
        default=1000,
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=50,
    )

    args = parser.parse_args()

    if not 10 <= args.samples <= 10000:
        parser.error("Samples must be between 10 and 10000")

    if not 1 <= args.iterations <= 200:
        parser.error("Iterations must be between 1 and 200")

    settings.prepare_directories()

    baseline_values = [float(18 + index % 5) for index in range(args.samples)]

    observation_values = [
        80.0 if index % 10 == 0 else float(18 + index % 5) for index in range(args.samples)
    ]

    baseline, observations = make_baseline_and_observations(
        observation_values,
        baseline_values=baseline_values,
    )

    engine = AnalyticsEngine()

    engine.analyze_metric(
        baseline,
        observations,
    )

    durations: list[float] = []

    expected_anomalies = (args.samples + 9) // 10

    for _ in range(args.iterations):
        started = time.perf_counter()

        result = engine.analyze_metric(
            baseline,
            observations,
        )

        durations.append((time.perf_counter() - started) * 1000)

        if len(result.anomalies) != expected_anomalies:
            raise RuntimeError("Unexpected synthetic anomaly count")

    ordered = sorted(durations)

    p95_index = (95 * len(ordered) + 99) // 100 - 1

    average = statistics.mean(durations)

    result_data = {
        "timestamp": datetime.now(UTC).isoformat(),
        "dataset": "synthetic",
        "baseline_samples": args.samples,
        "observation_samples": args.samples,
        "iterations": args.iterations,
        "expected_anomalies": expected_anomalies,
        "average_duration_ms": average,
        "median_duration_ms": statistics.median(durations),
        "p95_duration_ms": ordered[p95_index],
        "minimum_duration_ms": min(durations),
        "maximum_duration_ms": max(durations),
        "observations_per_second": (args.samples / (average / 1000) if average > 0 else None),
    }

    output = settings.benchmark_dir / f"analytics-benchmark-{args.samples}.json"

    output.write_text(
        json.dumps(result_data, indent=2),
        encoding="utf-8",
    )

    print("===== STATISTICAL ENGINE BENCHMARK =====")

    print(json.dumps(result_data, indent=2))

    print(f"\nReport saved: {output}")
    print("\n===== BENCHMARK FINISHED =====")


if __name__ == "__main__":
    main()
