import platform
import statistics
import time
from collections.abc import Callable
from datetime import UTC, datetime

import psutil

from wintrace.analytics.statistics import percentile
from wintrace.benchmarking.models import (
    BenchmarkConfig,
    BenchmarkEnvironment,
    BenchmarkResult,
    BenchmarkSample,
)


def capture_environment() -> BenchmarkEnvironment:
    return BenchmarkEnvironment(
        operating_system=platform.platform(),
        architecture=platform.machine(),
        python_version=platform.python_version(),
        logical_processors=psutil.cpu_count() or 1,
        physical_memory_bytes=psutil.virtual_memory().total,
    )


class BenchmarkRunner:
    def __init__(
        self,
        config: BenchmarkConfig | None = None,
    ) -> None:
        self.config = config or BenchmarkConfig()

    def run(
        self,
        name: str,
        workload: Callable[[], object],
        setup: Callable[[], None] | None = None,
        cleanup: Callable[[], None] | None = None,
    ) -> BenchmarkResult:
        if not name.strip():
            raise ValueError("Benchmark name cannot be empty")

        process = psutil.Process()

        samples: list[BenchmarkSample] = []

        for _ in range(self.config.warmup_iterations):
            try:
                if setup is not None:
                    setup()

                workload()

            finally:
                if cleanup is not None:
                    cleanup()

        for iteration in range(1, self.config.iterations + 1):
            try:
                if setup is not None:
                    setup()

                rss_before = process.memory_info().rss

                cpu_started = time.process_time_ns()
                started = time.perf_counter_ns()

                workload()

                finished = time.perf_counter_ns()
                cpu_finished = time.process_time_ns()

                rss_after = process.memory_info().rss

                samples.append(
                    BenchmarkSample(
                        iteration=iteration,
                        duration_ms=(finished - started) / 1_000_000,
                        cpu_time_ms=(cpu_finished - cpu_started) / 1_000_000,
                        rss_before_bytes=rss_before,
                        rss_after_bytes=rss_after,
                        rss_delta_bytes=rss_after - rss_before,
                    )
                )

            finally:
                if cleanup is not None:
                    cleanup()

        durations = [sample.duration_ms for sample in samples]

        average = statistics.mean(durations)

        throughput = (
            self.config.operations_per_iteration / (average / 1000) if average > 0 else None
        )

        return BenchmarkResult(
            name=name,
            timestamp=datetime.now(UTC),
            environment=capture_environment(),
            config=self.config.model_copy(deep=True),
            samples=samples,
            minimum_ms=min(durations),
            maximum_ms=max(durations),
            mean_ms=average,
            median_ms=statistics.median(durations),
            p95_ms=percentile(durations, 95),
            p99_ms=percentile(durations, 99),
            standard_deviation_ms=statistics.pstdev(durations),
            mean_cpu_time_ms=statistics.mean(sample.cpu_time_ms for sample in samples),
            maximum_sampled_rss_bytes=max(
                max(sample.rss_before_bytes, sample.rss_after_bytes) for sample in samples
            ),
            mean_rss_delta_bytes=statistics.mean(sample.rss_delta_bytes for sample in samples),
            operations_per_second=throughput,
        )
