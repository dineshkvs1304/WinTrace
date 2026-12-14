import pytest

from wintrace.benchmarking.models import BenchmarkConfig
from wintrace.benchmarking.runner import BenchmarkRunner


def test_benchmark_result() -> None:
    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=3,
        )
    )

    result = runner.run("simple", lambda: sum(range(100)))

    assert len(result.samples) == 3
    assert result.minimum_ms <= result.median_ms
    assert result.median_ms <= result.maximum_ms
    assert result.p95_ms <= result.maximum_ms
    assert result.mean_cpu_time_ms >= 0
    assert result.maximum_sampled_rss_bytes > 0


def test_warmup_excluded() -> None:
    calls = []

    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=2,
            iterations=3,
        )
    )

    result = runner.run(
        "warmup",
        lambda: calls.append(1),
    )

    assert len(calls) == 5
    assert len(result.samples) == 3


def test_setup_and_cleanup() -> None:
    calls = []

    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=1,
            iterations=2,
        )
    )

    runner.run(
        "lifecycle",
        lambda: calls.append("run"),
        setup=lambda: calls.append("setup"),
        cleanup=lambda: calls.append("cleanup"),
    )

    assert calls == [
        "setup",
        "run",
        "cleanup",
        "setup",
        "run",
        "cleanup",
        "setup",
        "run",
        "cleanup",
    ]


def test_cleanup_on_failure() -> None:
    calls = []

    def fail() -> None:
        raise RuntimeError("Workload failed")

    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=2,
        )
    )

    with pytest.raises(RuntimeError):
        runner.run(
            "failure",
            fail,
            cleanup=lambda: calls.append("cleanup"),
        )

    assert calls == ["cleanup"]


def test_invalid_name() -> None:
    with pytest.raises(ValueError):
        BenchmarkRunner().run("", lambda: None)


def test_throughput() -> None:
    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=3,
            operations_per_iteration=100,
        )
    )

    result = runner.run(
        "throughput",
        lambda: sum(range(100)),
    )

    assert result.operations_per_second is not None

    assert result.operations_per_second == pytest.approx(100 / (result.mean_ms / 1000))
