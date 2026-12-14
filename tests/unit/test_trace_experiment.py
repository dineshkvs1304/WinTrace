from unittest.mock import MagicMock, patch

import pytest

from wintrace.tracing.experiment import (
    CpuTraceExperiment,
    sample_cpu,
)
from wintrace.tracing.models import TraceSession
from wintrace.tracing.workload import CpuWorkload


@pytest.mark.parametrize("workers", [0, -1, 5])
def test_invalid_workers(workers: int) -> None:
    with pytest.raises(ValueError):
        CpuWorkload(workers=workers)


@pytest.mark.parametrize("duration", [0, -1, 31])
def test_invalid_duration(duration: float) -> None:
    with pytest.raises(ValueError):
        CpuWorkload(duration=duration)


def test_cpu_sampling() -> None:
    with patch(
        "wintrace.tracing.experiment.psutil.cpu_percent",
        return_value=25.0,
    ):
        assert sample_cpu(3) == [25.0, 25.0, 25.0]


def test_invalid_sampling_duration() -> None:
    with pytest.raises(ValueError):
        sample_cpu(0)


def test_cpu_experiment() -> None:
    recorder = MagicMock()

    recorder.stop.return_value = TraceSession(
        session_id="test",
        profile="CPU",
        state="completed",
    )

    with (
        patch("wintrace.tracing.experiment.CpuWorkload") as workload,
        patch(
            "wintrace.tracing.experiment.sample_cpu",
            side_effect=[
                [10.0, 20.0],
                [40.0, 60.0],
                [10.0, 20.0],
            ],
        ),
        patch("wintrace.tracing.experiment.time") as clock,
    ):
        clock.monotonic.side_effect = [100.0, 106.0]

        result = CpuTraceExperiment(recorder).run(
            workload_seconds=2,
            baseline_seconds=2,
            recovery_seconds=2,
        )

    assert result.duration_seconds == 6.0
    assert result.baseline_cpu_percent == 15.0
    assert result.workload_cpu_percent == 50.0
    assert result.recovery_cpu_percent == 15.0
    assert result.peak_cpu_percent == 60.0
    assert result.samples_collected == 6

    workload.return_value.stop.assert_called_once()
    recorder.stop.assert_called_once()


def test_failed_experiment_cleanup() -> None:
    recorder = MagicMock()

    with patch(
        "wintrace.tracing.experiment.sample_cpu",
        side_effect=RuntimeError("Sampling failed"),
    ):
        with pytest.raises(RuntimeError):
            CpuTraceExperiment(recorder).run()

    recorder.cancel.assert_called_once()


def test_invalid_experiment_duration() -> None:
    recorder = MagicMock()

    with pytest.raises(ValueError):
        CpuTraceExperiment(recorder).run(baseline_seconds=0)

    recorder.start.assert_not_called()
