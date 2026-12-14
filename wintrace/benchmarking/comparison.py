from wintrace.benchmarking.models import (
    BenchmarkComparison,
    BenchmarkResult,
    ComparisonStatus,
)


def calculate_improvement(
    baseline: float,
    candidate: float,
) -> float | None:
    if baseline <= 0:
        return None

    return (baseline - candidate) / baseline * 100


def compare_benchmarks(
    baseline: BenchmarkResult,
    candidate: BenchmarkResult,
    tolerance_percent: float = 5.0,
) -> BenchmarkComparison:
    if not 0 <= tolerance_percent <= 100:
        raise ValueError("Tolerance must be between 0 and 100")

    if baseline.config.operations_per_iteration != candidate.config.operations_per_iteration:
        raise ValueError("Benchmark operation counts must match")

    if baseline.environment != candidate.environment:
        raise ValueError("Benchmark environments must match")

    improvement = calculate_improvement(
        baseline.median_ms,
        candidate.median_ms,
    )

    p95_improvement = calculate_improvement(
        baseline.p95_ms,
        candidate.p95_ms,
    )

    speedup = baseline.median_ms / candidate.median_ms if candidate.median_ms > 0 else None

    status: ComparisonStatus = "unchanged"

    if improvement is not None and p95_improvement is not None:
        if improvement < -tolerance_percent or p95_improvement < -tolerance_percent:
            status = "regressed"

        elif improvement > tolerance_percent:
            status = "improved"

    return BenchmarkComparison(
        baseline_name=baseline.name,
        candidate_name=candidate.name,
        baseline_median_ms=baseline.median_ms,
        candidate_median_ms=candidate.median_ms,
        baseline_p95_ms=baseline.p95_ms,
        candidate_p95_ms=candidate.p95_ms,
        improvement_percent=improvement,
        p95_improvement_percent=p95_improvement,
        speedup=speedup,
        tolerance_percent=tolerance_percent,
        status=status,
    )
