from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.storage.store import TelemetryStore


def test_empty_statistics(
    store: TelemetryStore,
) -> None:
    stats = store.maintenance.statistics()

    assert stats.total_records == 0
    assert stats.database_size_bytes > 0


def test_statistics_after_insert(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    stats = store.maintenance.statistics()

    assert stats.total_records == 1
    assert stats.table_counts["system_snapshots"] == 1


def test_retention(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    now = datetime.now(UTC)

    expired = telemetry_snapshot.model_copy(update={"timestamp": now - timedelta(days=10)})

    recent = telemetry_snapshot.model_copy(update={"timestamp": now})

    store.system.insert_many(
        [
            expired,
            recent,
        ]
    )

    result = store.maintenance.purge_expired(
        retention_days=7,
        now=now,
    )

    assert result.total_deleted == 1
    assert store.system.count() == 1
    assert store.system.latest() == recent


def test_retention_boundary(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    now = datetime.now(UTC)

    boundary = telemetry_snapshot.model_copy(update={"timestamp": now - timedelta(days=7)})

    store.system.insert(boundary)

    result = store.maintenance.purge_expired(
        retention_days=7,
        now=now,
    )

    assert result.total_deleted == 0


@pytest.mark.parametrize(
    "days",
    [0, -1, 366],
)
def test_invalid_retention(
    store: TelemetryStore,
    days: int,
) -> None:
    with pytest.raises(ValueError):
        store.maintenance.purge_expired(days)


def test_database_backup(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
    tmp_path: Path,
) -> None:
    store.system.insert(telemetry_snapshot)

    destination = store.maintenance.backup(tmp_path / "backup.db")

    restored = TelemetryStore(destination)

    assert restored.system.count() == 1
    assert restored.system.latest() == telemetry_snapshot
    assert restored.database.integrity_check()


def test_backup_same_path(
    store: TelemetryStore,
) -> None:
    with pytest.raises(ValueError):
        store.maintenance.backup(store.database.path)


def test_existing_backup(
    store: TelemetryStore,
    tmp_path: Path,
) -> None:
    destination = tmp_path / "existing.db"

    destination.touch()

    with pytest.raises(FileExistsError):
        store.maintenance.backup(destination)
