from pathlib import Path

import pytest

from wintrace.storage.database import (
    Database,
    DatabaseError,
)
from wintrace.storage.schema import SCHEMA_VERSION
from wintrace.storage.store import TelemetryStore
from wintrace.storage.utils import TABLE_NAMES


def test_database_created(
    store: TelemetryStore,
) -> None:
    assert store.database.path.is_file()


def test_schema_version(
    store: TelemetryStore,
) -> None:
    assert store.database.schema_version() == SCHEMA_VERSION


def test_wal_mode(
    store: TelemetryStore,
) -> None:
    assert store.maintenance.statistics().journal_mode == "wal"


def test_integrity(
    store: TelemetryStore,
) -> None:
    assert store.database.integrity_check()


def test_all_tables(
    store: TelemetryStore,
) -> None:
    stats = store.maintenance.statistics()

    assert set(stats.table_counts) == set(TABLE_NAMES)


def test_initialization_idempotent(
    store: TelemetryStore,
) -> None:
    store.database.initialize()

    assert store.database.schema_version() == SCHEMA_VERSION


def test_future_schema_rejected(
    tmp_path: Path,
) -> None:
    database = Database(tmp_path / "future.db")

    database.initialize()

    with database.transaction() as connection:
        connection.execute("PRAGMA user_version = 999")

    with pytest.raises(DatabaseError):
        database.initialize()


def test_transaction_commit(
    store: TelemetryStore,
) -> None:
    with store.database.transaction() as connection:
        connection.execute("CREATE TABLE transaction_test (value INTEGER)")

        connection.execute("INSERT INTO transaction_test VALUES (10)")

    with store.database.connection() as connection:
        row = connection.execute("SELECT value FROM transaction_test").fetchone()

    assert row[0] == 10


def test_transaction_rollback(
    store: TelemetryStore,
) -> None:
    with store.database.transaction() as connection:
        connection.execute("CREATE TABLE rollback_test (value INTEGER)")

    with pytest.raises(RuntimeError):
        with store.database.transaction() as connection:
            connection.execute("INSERT INTO rollback_test VALUES (10)")

            raise RuntimeError("Rollback test")

    with store.database.connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM rollback_test").fetchone()[0]

    assert count == 0


def test_checkpoint(
    store: TelemetryStore,
) -> None:
    result = store.database.checkpoint()

    assert len(result) == 3
