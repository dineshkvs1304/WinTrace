import json
from pathlib import Path

from scripts.benchmark_optimization import DatabaseWorkload
from wintrace.benchmarking.models import BenchmarkConfig
from wintrace.benchmarking.runner import BenchmarkRunner
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.reports.benchmark_report import (
    export_benchmark_report,
)


def test_benchmark_report(tmp_path: Path) -> None:
    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=2,
        )
    )

    result = runner.run(
        "report",
        lambda: sum(range(100)),
    )

    path = export_benchmark_report(
        [result],
        tmp_path / "benchmark.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["results"][0]["name"] == "report"
    assert len(payload["results"][0]["samples"]) == 2
    assert payload["comparisons"] == []


def test_database_benchmark(
    tmp_path: Path,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    snapshots = [telemetry_snapshot.model_copy(deep=True) for _ in range(10)]

    workload = DatabaseWorkload(
        tmp_path,
        snapshots,
        batch=True,
    )

    runner = BenchmarkRunner(
        BenchmarkConfig(
            warmup_iterations=0,
            iterations=2,
            operations_per_iteration=10,
        )
    )

    result = runner.run(
        "database",
        workload.run,
        setup=workload.setup,
        cleanup=workload.cleanup,
    )

    assert len(result.samples) == 2
    assert not list(tmp_path.glob("*.db"))
