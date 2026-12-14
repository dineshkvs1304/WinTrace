import json
import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from wintrace.analytics.engine import AnalyticsEngine
from wintrace.collectors.event_models import EventCollection
from wintrace.config import settings
from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.process_ranking import (
    RankingMetric,
    rank_processes,
)
from wintrace.diagnostics.recommendations import RecommendationEngine
from wintrace.diagnostics.reliability import ReliabilityAnalyzer
from wintrace.logging_setup import configure_logging
from wintrace.service.config import ServiceSettings
from wintrace.service.manager import TelemetryService
from wintrace.storage.database import DatabaseError
from wintrace.storage.store import TelemetryStore
from wintrace.storage.utils import utc_timestamp

logger = logging.getLogger("wintrace.api")

Hours = Annotated[int, Query(ge=1, le=168)]
Limit = Annotated[int, Query(ge=1, le=10000)]


def require_data[T](value: T | None, message: str) -> T:
    if value is None:
        raise HTTPException(
            status_code=404,
            detail=message,
        )

    return value


def read_snapshots[T: BaseModel](
    store: TelemetryStore,
    table: str,
    model: type[T],
    start: datetime,
    end: datetime,
    limit: int = 10000,
) -> list[T]:
    allowed_tables = {
        "system_snapshots",
        "process_snapshots",
        "power_snapshots",
    }

    if table not in allowed_tables:
        raise ValueError("Unsupported snapshot table")

    with store.database.connection() as connection:
        rows = connection.execute(
            f"""
            SELECT payload
            FROM {table}
            WHERE timestamp >= ? AND timestamp <= ?
            ORDER BY timestamp DESC, id DESC
            LIMIT ?
            """,
            (
                utc_timestamp(start),
                utc_timestamp(end),
                limit,
            ),
        ).fetchall()

    return [model.model_validate_json(row["payload"]) for row in reversed(rows)]


def read_reports(
    directory: Path,
    pattern: str,
    limit: int,
) -> list[dict[str, Any]]:
    files = sorted(
        directory.glob(pattern),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    reports: list[dict[str, Any]] = []

    for path in files[:limit]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))

            if not isinstance(payload, dict):
                continue

            reports.append(
                {
                    "filename": path.name,
                    "report": payload,
                }
            )

        except (OSError, ValueError):
            logger.warning(
                "Unable to read report: %s",
                path.name,
            )

    return reports


def create_app(
    store: TelemetryStore | None = None,
    collect_background: bool = True,
) -> FastAPI:

    @asynccontextmanager
    async def lifespan(
        application: FastAPI,
    ) -> AsyncIterator[None]:
        configure_logging()

        active_store = store or TelemetryStore()

        application.state.store = active_store
        application.state.service = None

        service: TelemetryService | None = None

        try:
            if collect_background:
                config = ServiceSettings(
                    enable_retention=False,
                )

                service = TelemetryService(
                    store=active_store,
                    config=config,
                )

                service.start()
                application.state.service = service

            yield

        finally:
            if service is not None:
                unfinished = service.stop()

                if unfinished:
                    logger.error(
                        "Workers did not stop: %s",
                        unfinished,
                    )

    app = FastAPI(
        title="WinTrace API",
        description=(
            "Windows performance telemetry, diagnostics, reliability analysis and optimization."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "testserver"],
    )

    def get_store(request: Request) -> TelemetryStore:
        active_store: TelemetryStore = request.app.state.store
        return active_store

    @app.exception_handler(DatabaseError)
    async def database_error(
        request: Request,
        error: DatabaseError,
    ) -> JSONResponse:
        logger.error("Database operation failed: %s", error)

        return JSONResponse(
            status_code=503,
            content={"detail": "Telemetry database is temporarily unavailable."},
        )

    @app.exception_handler(sqlite3.Error)
    async def sqlite_error(
        request: Request,
        error: sqlite3.Error,
    ) -> JSONResponse:
        logger.error("SQLite operation failed: %s", error)

        return JSONResponse(
            status_code=503,
            content={"detail": "Telemetry database is temporarily unavailable."},
        )

    dashboard_dir = Path(__file__).resolve().parents[2] / "dashboard"

    app.mount("/static", StaticFiles(directory=dashboard_dir / "static"), name="static")

    @app.get("/dashboard", include_in_schema=False)
    def dashboard() -> FileResponse:
        return FileResponse(dashboard_dir / "templates" / "index.html")

    @app.get("/", tags=["Application"])
    def root() -> dict[str, str]:
        return {
            "application": "WinTrace",
            "version": "0.1.0",
            "documentation": "/docs",
            "health": "/api/health",
        }

    @app.get("/api/health", tags=["Application"])
    def health(request: Request) -> dict[str, Any]:
        active_store = get_store(request)

        service: TelemetryService | None = request.app.state.service

        latest = active_store.system.latest()

        telemetry_age = (
            max(
                0.0,
                (datetime.now(UTC) - latest.timestamp).total_seconds(),
            )
            if latest is not None
            else None
        )

        return {
            "status": "available",
            "telemetry_age_seconds": telemetry_age,
            "telemetry_fresh": (telemetry_age is not None and telemetry_age <= 60),
            "timestamp": datetime.now(UTC),
            "database": active_store.maintenance.statistics(),
            "collection_enabled": service is not None,
            "service": (service.health() if service is not None else None),
        }

    @app.get("/api/system/latest", tags=["System"])
    def latest_system(request: Request) -> Any:
        return require_data(
            get_store(request).system.latest(),
            "System telemetry is not available yet.",
        )

    @app.get("/api/system/history", tags=["System"])
    def system_history(
        request: Request,
        hours: Hours = 1,
        limit: Limit = 2000,
    ) -> Any:
        end = datetime.now(UTC)
        start = end - timedelta(hours=hours)

        return get_store(request).system.history(
            start,
            end,
            limit=limit,
        )

    @app.get("/api/system/summary", tags=["System"])
    def system_summary(
        request: Request,
        hours: Hours = 1,
    ) -> Any:
        end = datetime.now(UTC)

        return get_store(request).system.aggregate(
            end - timedelta(hours=hours),
            end,
        )

    @app.get("/api/processes", tags=["Processes"])
    def processes(
        request: Request,
        metric: RankingMetric = "cpu",
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> dict[str, Any]:
        snapshot = require_data(
            get_store(request).devices.latest_processes(),
            "Process telemetry is not available yet.",
        )

        return {
            "timestamp": snapshot.timestamp,
            "discovered_processes": snapshot.discovered_processes,
            "collected_processes": snapshot.collected_processes,
            "baseline_established": snapshot.baseline_established,
            "ranking_metric": metric,
            "processes": rank_processes(
                snapshot.processes,
                metric,
                limit,
            ),
            "warnings": snapshot.warnings,
        }

    @app.get("/api/hardware", tags=["Device"])
    def hardware(request: Request) -> Any:
        return require_data(
            get_store(request).devices.latest_hardware(),
            "Hardware information is not available yet.",
        )

    @app.get("/api/power", tags=["Device"])
    def power(request: Request) -> Any:
        return require_data(
            get_store(request).devices.latest_power(),
            "Power telemetry is not available yet.",
        )

    @app.get("/api/power/history", tags=["Device"])
    def power_history(
        request: Request,
        hours: Hours = 1,
        limit: Limit = 1000,
    ) -> Any:
        end = datetime.now(UTC)

        return get_store(request).devices.power_history(
            end - timedelta(hours=hours),
            end,
            limit=limit,
        )

    @app.get("/api/events", tags=["Reliability"])
    def events(
        request: Request,
        hours: Hours = 24,
        limit: Limit = 100,
        category: str | None = None,
    ) -> Any:
        end = datetime.now(UTC)

        return get_store(request).events.history(
            end - timedelta(hours=hours),
            end,
            category=category,
            limit=limit,
        )

    @app.get("/api/reliability", tags=["Reliability"])
    def reliability(
        request: Request,
        hours: Hours = 24,
    ) -> Any:
        end = datetime.now(UTC)
        start = end - timedelta(hours=hours)

        stored_events = get_store(request).events.history(
            start,
            end,
            limit=10000,
        )

        collection = EventCollection(
            timestamp=end,
            window_start=start,
            window_end=end,
            collection_duration_ms=0,
            channels=["System", "Application"],
            events=stored_events,
            warnings=[
                "Analysis uses stored events. "
                "Complete Windows Event Log coverage is not guaranteed."
            ],
            truncated_channels=(["Stored event query"] if len(stored_events) >= 10000 else []),
        )

        return ReliabilityAnalyzer().analyze(collection)

    @app.get("/api/traces", tags=["Performance"])
    def traces(
        request: Request,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> dict[str, Any]:
        active_store = get_store(request)

        return {
            "analyses": active_store.traces.recent_analyses(
                limit=limit,
            ),
            "experiments": active_store.traces.recent_experiments(
                limit=limit,
            ),
        }

    @app.get("/api/benchmarks", tags=["Performance"])
    def benchmarks(
        limit: Annotated[int, Query(ge=1, le=20)] = 5,
    ) -> dict[str, Any]:
        return {
            "components": read_reports(
                settings.benchmark_dir,
                "components-*.json",
                limit,
            ),
            "database_optimization": read_reports(
                settings.benchmark_dir,
                "database-optimization-*.json",
                limit,
            ),
        }

    @app.get("/api/diagnostics", tags=["Analysis"])
    def diagnostics(
        request: Request,
        minutes: Annotated[int, Query(ge=1, le=60)] = 5,
    ) -> Any:
        from wintrace.collectors.hardware_models import PowerSnapshot
        from wintrace.collectors.models import TelemetrySnapshot
        from wintrace.collectors.process_models import ProcessSnapshot

        active_store = get_store(request)

        end = datetime.now(UTC)
        start = end - timedelta(minutes=minutes)

        system_samples = read_snapshots(
            active_store,
            "system_snapshots",
            TelemetrySnapshot,
            start,
            end,
        )

        if not system_samples:
            raise HTTPException(
                status_code=404,
                detail="Insufficient recent telemetry for diagnostics.",
            )

        process_samples = read_snapshots(
            active_store,
            "process_snapshots",
            ProcessSnapshot,
            start,
            end,
        )

        power_samples = read_snapshots(
            active_store,
            "power_snapshots",
            PowerSnapshot,
            start,
            end,
        )

        stored_events = active_store.events.history(
            start,
            end,
            limit=1000,
        )

        return DiagnosticEngine().analyze(
            system_samples,
            process_samples,
            power_samples,
            stored_events,
        )

    @app.get("/api/analytics", tags=["Analysis"])
    def analytics(
        request: Request,
        minutes: Annotated[int, Query(ge=1, le=30)] = 2,
    ) -> Any:
        from wintrace.collectors.models import TelemetrySnapshot

        active_store = get_store(request)

        end = datetime.now(UTC)
        split = end - timedelta(minutes=minutes)
        start = split - timedelta(minutes=minutes)

        baseline = read_snapshots(
            active_store,
            "system_snapshots",
            TelemetrySnapshot,
            start,
            split,
        )

        observations = read_snapshots(
            active_store,
            "system_snapshots",
            TelemetrySnapshot,
            split,
            end,
        )

        baseline = [sample for sample in baseline if sample.timestamp < split]

        if len(baseline) < 10 or len(observations) < 10:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Insufficient telemetry for baseline comparison. "
                    "Allow background collection to continue."
                ),
            )

        return AnalyticsEngine().analyze(
            baseline,
            observations,
        )

    @app.get("/api/recommendations", tags=["Analysis"])
    def recommendations(request: Request) -> Any:
        active_store = get_store(request)

        latest = require_data(
            active_store.system.latest(),
            "System telemetry is not available yet.",
        )

        age = (datetime.now(UTC) - latest.timestamp).total_seconds()

        if age > 60:
            raise HTTPException(
                status_code=409,
                detail="System telemetry is stale.",
            )

        history = active_store.system.history(
            latest.timestamp - timedelta(minutes=2),
            latest.timestamp,
            limit=1000,
        )

        return RecommendationEngine().generate(
            latest=latest,
            history=history,
            processes=active_store.devices.latest_processes(),
            power=active_store.devices.latest_power(),
        )

    return app


app = create_app()
