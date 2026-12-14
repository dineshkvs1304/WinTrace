from datetime import datetime

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.storage.database import Database
from wintrace.storage.models import (
    SystemAggregate,
    SystemHistoryPoint,
)
from wintrace.storage.utils import (
    utc_timestamp,
    validate_limit,
    validate_time_range,
)

INSERT_SYSTEM = """
INSERT INTO system_snapshots (
    timestamp,
    cpu_percent,
    memory_percent,
    memory_used_bytes,
    process_count,
    disk_read_bps,
    disk_write_bps,
    network_sent_bps,
    network_received_bps,
    collection_duration_ms,
    payload
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def snapshot_values(
    snapshot: TelemetrySnapshot,
) -> tuple[object, ...]:
    disk = snapshot.disk_io
    network = snapshot.network

    return (
        utc_timestamp(snapshot.timestamp),
        snapshot.cpu.utilization_percent,
        snapshot.memory.utilization_percent,
        snapshot.memory.used_bytes,
        snapshot.system.process_count,
        disk.read_bytes_per_second if disk else None,
        disk.write_bytes_per_second if disk else None,
        network.sent_bytes_per_second if network else None,
        network.received_bytes_per_second if network else None,
        snapshot.collection_duration_ms,
        snapshot.model_dump_json(),
    )


class SystemRepository:
    def __init__(
        self,
        database: Database,
    ) -> None:
        self.database = database

    def insert(
        self,
        snapshot: TelemetrySnapshot,
    ) -> int:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                INSERT_SYSTEM,
                snapshot_values(snapshot),
            )

            if cursor.lastrowid is None:
                raise RuntimeError("System snapshot insert failed")

            return cursor.lastrowid

    def insert_many(
        self,
        snapshots: list[TelemetrySnapshot],
    ) -> int:
        if not snapshots:
            return 0

        values = [snapshot_values(snapshot) for snapshot in snapshots]

        with self.database.transaction() as connection:
            connection.executemany(
                INSERT_SYSTEM,
                values,
            )

        return len(values)

    def latest(self) -> TelemetrySnapshot | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM system_snapshots
                ORDER BY timestamp DESC, id DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return TelemetrySnapshot.model_validate_json(row["payload"])

    def history(
        self,
        start: datetime,
        end: datetime,
        limit: int = 1000,
    ) -> list[SystemHistoryPoint]:
        validate_limit(limit)

        start_value, end_value = validate_time_range(start, end)

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    timestamp,
                    cpu_percent,
                    memory_percent,
                    memory_used_bytes,
                    process_count,
                    disk_read_bps,
                    disk_write_bps,
                    network_sent_bps,
                    network_received_bps
                FROM system_snapshots
                WHERE timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC, id ASC
                LIMIT ?
                """,
                (
                    start_value,
                    end_value,
                    limit,
                ),
            ).fetchall()

        return [SystemHistoryPoint.model_validate(dict(row)) for row in rows]

    def aggregate(
        self,
        start: datetime,
        end: datetime,
    ) -> SystemAggregate:
        start_value, end_value = validate_time_range(start, end)

        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT
                    COUNT(*) AS sample_count,
                    AVG(cpu_percent) AS average_cpu,
                    MIN(cpu_percent) AS minimum_cpu,
                    MAX(cpu_percent) AS maximum_cpu,
                    AVG(memory_percent) AS average_memory,
                    MIN(memory_percent) AS minimum_memory,
                    MAX(memory_percent) AS maximum_memory
                FROM system_snapshots
                WHERE timestamp BETWEEN ? AND ?
                """,
                (start_value, end_value),
            ).fetchone()

        return SystemAggregate.model_validate(dict(row))

    def count(self) -> int:
        with self.database.connection() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()[0])
