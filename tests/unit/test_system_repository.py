from datetime import UTC, datetime, timedelta

import pytest

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.storage.store import TelemetryStore


def test_empty_repository(
    store: TelemetryStore,
) -> None:
    assert store.system.count() == 0
    assert store.system.latest() is None


def test_insert(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    row_id = store.system.insert(telemetry_snapshot)

    assert row_id > 0
    assert store.system.count() == 1


def test_snapshot_roundtrip(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    assert store.system.latest() == telemetry_snapshot


def test_batch_insert(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    assert store.system.insert_many([telemetry_snapshot] * 10) == 10

    assert store.system.count() == 10


def test_empty_batch(
    store: TelemetryStore,
) -> None:
    assert store.system.insert_many([]) == 0


def test_history(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    now = telemetry_snapshot.timestamp

    history = store.system.history(
        now - timedelta(minutes=1),
        now + timedelta(minutes=1),
    )

    assert len(history) == 1
    assert history[0].cpu_percent == 25.0


def test_history_limit(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert_many([telemetry_snapshot] * 10)

    now = telemetry_snapshot.timestamp

    history = store.system.history(
        now - timedelta(minutes=1),
        now + timedelta(minutes=1),
        limit=3,
    )

    assert len(history) == 3


def test_history_outside_window(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    now = telemetry_snapshot.timestamp

    assert (
        store.system.history(
            now + timedelta(days=1),
            now + timedelta(days=2),
        )
        == []
    )


def test_aggregate(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert_many([telemetry_snapshot] * 5)

    now = telemetry_snapshot.timestamp

    aggregate = store.system.aggregate(
        now - timedelta(minutes=1),
        now + timedelta(minutes=1),
    )

    assert aggregate.sample_count == 5
    assert aggregate.average_cpu == 25.0
    assert aggregate.average_memory == 50.0


def test_empty_aggregate(
    store: TelemetryStore,
) -> None:
    now = datetime.now(UTC)

    aggregate = store.system.aggregate(
        now - timedelta(days=1),
        now,
    )

    assert aggregate.sample_count == 0
    assert aggregate.average_cpu is None


def test_invalid_range(
    store: TelemetryStore,
) -> None:
    now = datetime.now(UTC)

    with pytest.raises(ValueError):
        store.system.history(
            now,
            now - timedelta(days=1),
        )


def test_invalid_limit(
    store: TelemetryStore,
) -> None:
    now = datetime.now(UTC)

    with pytest.raises(ValueError):
        store.system.history(
            now,
            now,
            limit=0,
        )


def test_latest_by_timestamp(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    newer = telemetry_snapshot.model_copy(
        update={"timestamp": (telemetry_snapshot.timestamp + timedelta(seconds=10))}
    )

    store.system.insert(newer)
    store.system.insert(telemetry_snapshot)

    assert store.system.latest() == newer
