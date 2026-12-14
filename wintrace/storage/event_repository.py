import hashlib
import json
from datetime import datetime

from wintrace.collectors.event_models import WindowsEvent
from wintrace.storage.database import Database
from wintrace.storage.utils import (
    utc_timestamp,
    validate_limit,
    validate_time_range,
)


def event_key(event: WindowsEvent) -> str:
    identity: list[object] = [
        event.channel,
        event.record_id,
        utc_timestamp(event.timestamp),
        event.provider,
        event.event_id,
    ]

    if event.record_id is None:
        identity.append(event.event_data)

    encoded = json.dumps(
        identity,
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


class EventRepository:
    def __init__(
        self,
        database: Database,
    ) -> None:
        self.database = database

    def insert_many(
        self,
        events: list[WindowsEvent],
    ) -> int:
        if not events:
            return 0

        values = [
            (
                event_key(event),
                utc_timestamp(event.timestamp),
                event.channel,
                event.provider,
                event.event_id,
                event.record_id,
                event.severity,
                event.category,
                event.model_dump_json(),
            )
            for event in events
        ]

        with self.database.transaction() as connection:
            before = connection.total_changes

            connection.executemany(
                """
                INSERT INTO windows_events (
                    event_key,
                    timestamp,
                    channel,
                    provider,
                    event_id,
                    record_id,
                    severity,
                    category,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(event_key) DO NOTHING
                """,
                values,
            )

            return connection.total_changes - before

    def history(
        self,
        start: datetime,
        end: datetime,
        category: str | None = None,
        limit: int = 1000,
    ) -> list[WindowsEvent]:
        validate_limit(limit)

        start_value, end_value = validate_time_range(start, end)

        query = """
            SELECT payload
            FROM windows_events
            WHERE timestamp BETWEEN ? AND ?
        """

        parameters: list[object] = [
            start_value,
            end_value,
        ]

        if category is not None:
            query += " AND category = ?"
            parameters.append(category)

        query += """
            ORDER BY timestamp DESC, id DESC
            LIMIT ?
        """

        parameters.append(limit)

        with self.database.connection() as connection:
            rows = connection.execute(
                query,
                parameters,
            ).fetchall()

        return [WindowsEvent.model_validate_json(row["payload"]) for row in rows]

    def category_counts(self) -> dict[str, int]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT category, COUNT(*) AS count
                FROM windows_events
                GROUP BY category
                ORDER BY count DESC
                """
            ).fetchall()

        return {str(row["category"]): int(row["count"]) for row in rows}
