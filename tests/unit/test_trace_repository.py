from datetime import UTC, datetime

from wintrace.storage.store import TelemetryStore
from wintrace.tracing.models import (
    CpuExperimentResult,
    TraceAnalysis,
    TraceSession,
)


def make_analysis() -> TraceAnalysis:
    return TraceAnalysis(
        timestamp=datetime.now(UTC),
        source_file="test.csv",
        source_size_bytes=100,
        total_events=20,
        unique_event_types=2,
        provider_counts=[],
        event_type_counts=[],
        analysis_duration_ms=10,
    )


def make_experiment() -> CpuExperimentResult:
    return CpuExperimentResult(
        duration_seconds=20,
        baseline_cpu_percent=10,
        workload_cpu_percent=50,
        recovery_cpu_percent=15,
        peak_cpu_percent=60,
        worker_count=2,
        samples_collected=20,
        trace_session=TraceSession(
            session_id="test-session",
            profile="CPU",
            state="completed",
        ),
    )


def test_empty_trace_repository(
    store: TelemetryStore,
) -> None:
    assert store.traces.recent_analyses() == []
    assert store.traces.recent_experiments() == []


def test_analysis_roundtrip(
    store: TelemetryStore,
) -> None:
    analysis = make_analysis()

    store.traces.insert_analysis(analysis)

    assert store.traces.recent_analyses() == [analysis]


def test_experiment_roundtrip(
    store: TelemetryStore,
) -> None:
    experiment = make_experiment()

    assert store.traces.insert_experiment(experiment)

    assert store.traces.recent_experiments() == [experiment]


def test_duplicate_experiment(
    store: TelemetryStore,
) -> None:
    experiment = make_experiment()

    assert store.traces.insert_experiment(experiment)

    assert not store.traces.insert_experiment(experiment)

    assert len(store.traces.recent_experiments()) == 1
