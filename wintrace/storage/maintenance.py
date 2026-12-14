from datetime import UTC, datetime, timedelta
from pathlib import Path

from wintrace.storage.database import Database
from wintrace.storage.models import (
    DatabaseStatistics,
    RetentionResult,
)
from wintrace.storage.utils import (
    TABLE_NAMES,
    utc_timestamp,
)


def file_size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


class DatabaseMaintenance:
    def __init__(
        self,
        database: Database,
    ) -> None:
        self.database = database

    def statistics(self) -> DatabaseStatistics:
        counts: dict[str, int] = {}

        with self.database.connection() as connection:
            for table in TABLE_NAMES:
                counts[table] = int(
                    connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                )

            journal_mode = str(connection.execute("PRAGMA journal_mode").fetchone()[0])

        return DatabaseStatistics(
            database_path=str(self.database.path),
            schema_version=self.database.schema_version(),
            database_size_bytes=file_size(self.database.path),
            wal_size_bytes=file_size(Path(str(self.database.path) + "-wal")),
            journal_mode=journal_mode,
            table_counts=counts,
            total_records=sum(counts.values()),
        )

    def purge_expired(
        self,
        retention_days: int = 7,
        now: datetime | None = None,
    ) -> RetentionResult:
        if not 1 <= retention_days <= 365:
            raise ValueError("Retention must be between 1 and 365 days")

        reference = now or datetime.now(UTC)

        cutoff = reference - timedelta(days=retention_days)

        cutoff_value = utc_timestamp(cutoff)

        deleted: dict[str, int] = {}

        retained_tables = (
            "system_snapshots",
            "process_snapshots",
            "hardware_snapshots",
            "power_snapshots",
            "windows_events",
        )

        with self.database.transaction() as connection:
            for table in retained_tables:
                cursor = connection.execute(
                    f"""
                    DELETE FROM {table}
                    WHERE timestamp < ?
                    """,
                    (cutoff_value,),
                )

                deleted[table] = cursor.rowcount

        return RetentionResult(
            cutoff=cutoff,
            deleted_records=deleted,
            total_deleted=sum(deleted.values()),
        )

    def backup(
        self,
        destination: Path,
    ) -> Path:
        import sqlite3

        if destination.resolve() == self.database.path.resolve():
            raise ValueError("Backup destination must differ from source")

        if destination.exists():
            raise FileExistsError(destination)

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with self.database.connection() as source:
            target = sqlite3.connect(destination)

            try:
                source.backup(target)

            finally:
                target.close()

        return destination
