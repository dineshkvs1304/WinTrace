from datetime import UTC, datetime

from wintrace.storage.database import Database
from wintrace.storage.utils import (
    utc_timestamp,
    validate_limit,
)
from wintrace.tracing.models import (
    CpuExperimentResult,
    TraceAnalysis,
)


class TraceRepository:
    def __init__(
        self,
        database: Database,
    ) -> None:
        self.database = database

    def insert_analysis(
        self,
        analysis: TraceAnalysis,
    ) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO trace_analyses (
                    timestamp,
                    source_file,
                    total_events,
                    unique_event_types,
                    payload
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    utc_timestamp(analysis.timestamp),
                    analysis.source_file,
                    analysis.total_events,
                    analysis.unique_event_types,
                    analysis.model_dump_json(),
                ),
            )

    def insert_experiment(
        self,
        experiment: CpuExperimentResult,
    ) -> bool:
        timestamp = experiment.trace_session.started_at or datetime.now(UTC)

        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO cpu_experiments (
                    session_id,
                    timestamp,
                    worker_count,
                    baseline_cpu,
                    workload_cpu,
                    recovery_cpu,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO NOTHING
                """,
                (
                    experiment.trace_session.session_id,
                    utc_timestamp(timestamp),
                    experiment.worker_count,
                    experiment.baseline_cpu_percent,
                    experiment.workload_cpu_percent,
                    experiment.recovery_cpu_percent,
                    experiment.model_dump_json(),
                ),
            )

            return cursor.rowcount == 1

    def recent_analyses(
        self,
        limit: int = 20,
    ) -> list[TraceAnalysis]:
        validate_limit(limit)

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT payload
                FROM trace_analyses
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [TraceAnalysis.model_validate_json(row["payload"]) for row in rows]

    def recent_experiments(
        self,
        limit: int = 20,
    ) -> list[CpuExperimentResult]:
        validate_limit(limit)

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT payload
                FROM cpu_experiments
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [CpuExperimentResult.model_validate_json(row["payload"]) for row in rows]
