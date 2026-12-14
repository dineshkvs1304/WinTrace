import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.system import SystemCollector
from wintrace.storage.store import TelemetryStore


def test_real_telemetry_persistence(
    store: TelemetryStore,
) -> None:
    collector = SystemCollector()

    collector.collect()

    time.sleep(1)

    snapshot = collector.collect()

    store.system.insert(snapshot)

    assert store.system.latest() == snapshot


def test_persistence_after_reopen(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    reopened = TelemetryStore(store.database.path)

    assert reopened.system.latest() == telemetry_snapshot


def test_concurrent_writes(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(
            executor.map(
                store.system.insert,
                [telemetry_snapshot] * 40,
            )
        )

    assert len(set(results)) == 40
    assert store.system.count() == 40


def test_reader_during_writer(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    with store.database.transaction() as writer:
        writer.execute(
            """
            UPDATE system_snapshots
            SET cpu_percent = 90
            """
        )

        with store.database.connection() as reader:
            row = reader.execute("SELECT cpu_percent FROM system_snapshots").fetchone()

        assert row[0] == 25.0

    with store.database.connection() as reader:
        row = reader.execute("SELECT cpu_percent FROM system_snapshots").fetchone()

    assert row[0] == 90.0


def test_batch_storage(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    snapshots = [
        telemetry_snapshot.model_copy(
            update={"timestamp": (telemetry_snapshot.timestamp + timedelta(seconds=index))}
        )
        for index in range(1000)
    ]

    store.system.insert_many(snapshots)

    assert store.system.count() == 1000
    assert store.database.integrity_check()


def test_backup_reopen(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
    tmp_path: Path,
) -> None:
    store.system.insert_many([telemetry_snapshot] * 10)

    backup = store.maintenance.backup(tmp_path / "integration-backup.db")

    restored = TelemetryStore(backup)

    assert restored.system.count() == 10
    assert restored.database.integrity_check()
