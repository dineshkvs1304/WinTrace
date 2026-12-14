import json
from pathlib import Path

from wintrace.benchmarking.models import (
    BenchmarkComparison,
    BenchmarkResult,
)


def export_benchmark_report(
    results: list[BenchmarkResult],
    path: Path,
    comparisons: list[BenchmarkComparison] | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "results": [result.model_dump(mode="json") for result in results],
        "comparisons": [comparison.model_dump(mode="json") for comparison in comparisons or []],
    }

    path.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )

    return path


def format_benchmark(result: BenchmarkResult) -> str:
    throughput = result.operations_per_second

    throughput_text = f"{throughput:.2f}" if throughput is not None else "Unavailable"

    return "\n".join(
        [
            f"Benchmark: {result.name}",
            f"Iterations: {result.config.iterations}",
            f"Mean latency: {result.mean_ms:.3f} ms",
            f"Median latency: {result.median_ms:.3f} ms",
            f"P95 latency: {result.p95_ms:.3f} ms",
            f"P99 latency: {result.p99_ms:.3f} ms",
            f"Mean CPU time: {result.mean_cpu_time_ms:.3f} ms",
            (f"Maximum sampled RSS: {result.maximum_sampled_rss_bytes / 1024**2:.2f} MiB"),
            f"Throughput: {throughput_text} operations/sec",
        ]
    )


def format_comparison(
    comparison: BenchmarkComparison,
) -> str:
    improvement = comparison.improvement_percent
    speedup = comparison.speedup

    improvement_text = f"{improvement:.2f}%" if improvement is not None else "Unavailable"

    speedup_text = f"{speedup:.2f}x" if speedup is not None else "Unavailable"

    return "\n".join(
        [
            f"Baseline: {comparison.baseline_name}",
            f"Candidate: {comparison.candidate_name}",
            f"Baseline median: {comparison.baseline_median_ms:.3f} ms",
            f"Candidate median: {comparison.candidate_median_ms:.3f} ms",
            f"Latency reduction: {improvement_text}",
            f"Speedup: {speedup_text}",
            f"Status: {comparison.status.upper()}",
        ]
    )
