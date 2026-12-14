import statistics
import time

import psutil

from wintrace.tracing.models import CpuExperimentResult
from wintrace.tracing.recorder import TraceRecorder
from wintrace.tracing.workload import CpuWorkload


def sample_cpu(seconds: int) -> list[float]:
    if not 1 <= seconds <= 30:
        raise ValueError("Invalid CPU sampling duration")

    return [psutil.cpu_percent(interval=1.0) for _ in range(seconds)]


class CpuTraceExperiment:
    def __init__(
        self,
        recorder: TraceRecorder | None = None,
    ) -> None:
        self.recorder = recorder or TraceRecorder()

    def run(
        self,
        workers: int = 2,
        workload_seconds: int = 10,
        baseline_seconds: int = 5,
        recovery_seconds: int = 5,
    ) -> CpuExperimentResult:
        for duration in (
            workload_seconds,
            baseline_seconds,
            recovery_seconds,
        ):
            if not 1 <= duration <= 30:
                raise ValueError("Experiment durations must be between 1 and 30")

        workload = CpuWorkload(
            workers=workers,
            duration=float(workload_seconds),
        )

        started = time.monotonic()

        self.recorder.start("CPU")

        try:
            baseline = sample_cpu(baseline_seconds)

            workload.start()

            try:
                active = sample_cpu(workload_seconds)

            finally:
                workload.stop()

            recovery = sample_cpu(recovery_seconds)

            session = self.recorder.stop()

        except BaseException:
            self.recorder.cancel()
            raise

        samples = baseline + active + recovery

        return CpuExperimentResult(
            duration_seconds=time.monotonic() - started,
            baseline_cpu_percent=round(statistics.mean(baseline), 2),
            workload_cpu_percent=round(statistics.mean(active), 2),
            recovery_cpu_percent=round(statistics.mean(recovery), 2),
            peak_cpu_percent=max(samples),
            worker_count=workers,
            samples_collected=len(samples),
            trace_session=session,
        )
