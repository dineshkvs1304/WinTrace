from datetime import datetime

from wintrace.collectors.hardware_models import (
    HardwareSnapshot,
    PowerSnapshot,
)
from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.storage.database import Database
from wintrace.storage.utils import (
    utc_timestamp,
    validate_limit,
    validate_time_range,
)


class DeviceRepository:
    def __init__(
        self,
        database: Database,
    ) -> None:
        self.database = database

    def insert_processes(
        self,
        snapshot: ProcessSnapshot,
    ) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO process_snapshots (
                    timestamp,
                    process_count,
                    collection_duration_ms,
                    payload
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    utc_timestamp(snapshot.timestamp),
                    snapshot.collected_processes,
                    snapshot.collection_duration_ms,
                    snapshot.model_dump_json(),
                ),
            )

    def insert_hardware(
        self,
        snapshot: HardwareSnapshot,
    ) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO hardware_snapshots (
                    timestamp,
                    payload
                )
                VALUES (?, ?)
                """,
                (
                    utc_timestamp(snapshot.timestamp),
                    snapshot.model_dump_json(),
                ),
            )

    def insert_power(
        self,
        snapshot: PowerSnapshot,
    ) -> None:
        battery = snapshot.battery

        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO power_snapshots (
                    timestamp,
                    battery_percent,
                    plugged_in,
                    discharge_rate_mw,
                    payload
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    utc_timestamp(snapshot.timestamp),
                    battery.charge_percent,
                    battery.plugged_in,
                    battery.discharge_rate_mw,
                    snapshot.model_dump_json(),
                ),
            )

    def latest_processes(
        self,
    ) -> ProcessSnapshot | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM process_snapshots
                ORDER BY timestamp DESC, id DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return ProcessSnapshot.model_validate_json(row["payload"])

    def latest_hardware(
        self,
    ) -> HardwareSnapshot | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM hardware_snapshots
                ORDER BY timestamp DESC, id DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return HardwareSnapshot.model_validate_json(row["payload"])

    def latest_power(
        self,
    ) -> PowerSnapshot | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM power_snapshots
                ORDER BY timestamp DESC, id DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return PowerSnapshot.model_validate_json(row["payload"])

    def power_history(
        self,
        start: datetime,
        end: datetime,
        limit: int = 1000,
    ) -> list[PowerSnapshot]:
        validate_limit(limit)

        start_value, end_value = validate_time_range(start, end)

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT payload
                FROM power_snapshots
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

        return [PowerSnapshot.model_validate_json(row["payload"]) for row in rows]
