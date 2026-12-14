import pytest

from wintrace.benchmarking.comparison import (
    calculate_improvement,
    compare_benchmarks,
)
from wintrace.benchmarking.models import (
    BenchmarkConfig,
    BenchmarkResult,
)
from wintrace.benchmarking.runner import BenchmarkRunner


def make_result(
    median: float,
    p95: float,
) -> BenchmarkResult:
    result = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=2,
        )
    ).run("test", lambda: None)

    return result.model_copy(
        update={
            "median_ms": median,
            "p95_ms": p95,
        }
    )


def test_improvement() -> None:
    baseline = make_result(100, 120)
    candidate = make_result(25, 30)

    result = compare_benchmarks(
        baseline,
        candidate,
    )

    assert result.improvement_percent == 75
    assert result.speedup == 4
    assert result.status == "improved"


def test_regression() -> None:
    result = compare_benchmarks(
        make_result(100, 120),
        make_result(150, 180),
    )

    assert result.status == "regressed"
    assert result.improvement_percent == -50


def test_tail_latency_regression() -> None:
    result = compare_benchmarks(
        make_result(100, 120),
        make_result(80, 180),
    )

    assert result.status == "regressed"


def test_within_tolerance() -> None:
    result = compare_benchmarks(
        make_result(100, 120),
        make_result(98, 119),
    )

    assert result.status == "unchanged"


def test_zero_baseline() -> None:
    assert calculate_improvement(0, 10) is None


def test_operation_count_mismatch() -> None:
    baseline = make_result(100, 120)
    candidate = make_result(50, 60)

    candidate.config.operations_per_iteration = 100

    with pytest.raises(ValueError):
        compare_benchmarks(baseline, candidate)
