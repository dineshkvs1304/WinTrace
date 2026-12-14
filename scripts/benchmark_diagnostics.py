import argparse
import json
import statistics
import time
from datetime import UTC, datetime

from wintrace.config import settings
from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.scenarios import make_scenario


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark diagnostic engine execution.")

    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=1000,
    )

    args = parser.parse_args()

    if not 1 <= args.iterations <= 1000:
        parser.error("Iterations must be between 1 and 1000")

    if not 5 <= args.samples <= 10000:
        parser.error("Samples must be between 5 and 10000")

    settings.prepare_directories()

    samples = make_scenario(
        cpu=98,
        memory=96,
        disk=98,
        disk_io_mib=100,
        samples=args.samples,
    )

    engine = DiagnosticEngine()

    engine.analyze(samples)

    durations: list[float] = []

    for _ in range(args.iterations):
        started = time.perf_counter()

        report = engine.analyze(samples)

        elapsed = (time.perf_counter() - started) * 1000

        durations.append(elapsed)

        assert len(report.findings) == 4

    ordered = sorted(durations)

    p95_index = min(
        len(ordered) - 1,
        max(0, (95 * len(ordered) + 99) // 100 - 1),
    )

    result = {
        "timestamp": datetime.now(UTC).isoformat(),
        "dataset": "synthetic",
        "samples_per_analysis": args.samples,
        "iterations": args.iterations,
        "average_duration_ms": statistics.mean(durations),
        "median_duration_ms": statistics.median(durations),
        "p95_duration_ms": ordered[p95_index],
        "minimum_duration_ms": min(durations),
        "maximum_duration_ms": max(durations),
        "findings_per_analysis": 4,
    }

    output = settings.benchmark_dir / "diagnostic-engine-benchmark.json"

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("===== DIAGNOSTIC ENGINE BENCHMARK =====")

    print(json.dumps(result, indent=2))

    print(f"\nReport saved: {output}")

    print("\n===== BENCHMARK FINISHED =====")


if __name__ == "__main__":
    main()
