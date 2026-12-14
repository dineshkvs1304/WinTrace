import logging
import threading
import time
from datetime import UTC, datetime

from wintrace.service.config import (
    ServiceSettings,
    service_settings,
)
from wintrace.service.models import (
    ServiceHealth,
    ServiceState,
)
from wintrace.service.scheduler import Scheduler
from wintrace.service.tasks import CollectorTasks
from wintrace.storage.store import TelemetryStore

logger = logging.getLogger(__name__)


class TelemetryService:
    def __init__(
        self,
        store: TelemetryStore | None = None,
        config: ServiceSettings | None = None,
    ) -> None:
        self.store = store or TelemetryStore()

        self.config = config or service_settings

        self.tasks = CollectorTasks(
            self.store,
            self.config,
        )

        self.scheduler = Scheduler(
            retry_base=self.config.retry_base_seconds,
            retry_max=self.config.retry_max_seconds,
        )

        self._lock = threading.Lock()

        self._state: ServiceState = "created"

        self._started_at: datetime | None = None

        self._started_monotonic: float | None = None

        self._stopped_monotonic: float | None = None

        self._register_workers()

    def _register_workers(self) -> None:
        self.scheduler.register(
            "system",
            self.tasks.collect_system,
            self.config.system_interval,
        )

        if self.config.enable_processes:
            self.scheduler.register(
                "processes",
                self.tasks.collect_processes,
                self.config.process_interval,
            )

        if self.config.enable_power:
            self.scheduler.register(
                "power",
                self.tasks.collect_power,
                self.config.power_interval,
            )

        if self.config.enable_events:
            self.scheduler.register(
                "events",
                self.tasks.collect_events,
                self.config.event_interval,
            )

        if self.config.enable_hardware:
            self.scheduler.register(
                "hardware",
                self.tasks.collect_hardware,
                self.config.hardware_interval,
            )

        if self.config.enable_retention:
            self.scheduler.register(
                "retention",
                self.tasks.purge_expired,
                self.config.retention_interval,
            )

    def start(self) -> None:
        with self._lock:
            if self._state != "created":
                raise RuntimeError("Service has already been started or stopped")

            self._started_at = datetime.now(UTC)

            self._started_monotonic = time.monotonic()

            try:
                self.scheduler.start()

            except BaseException:
                self._state = "stopped"

                self._stopped_monotonic = time.monotonic()

                raise

            self._state = "running"

        logger.info("Telemetry service started")

    def stop(self) -> list[str]:
        with self._lock:
            if self._state == "stopped":
                return []

            self._state = "stopping"

            unfinished = self.scheduler.stop(self.config.shutdown_timeout)

            if not unfinished:
                self._state = "stopped"

                self._stopped_monotonic = time.monotonic()

        if unfinished:
            logger.error(
                "Workers still running: %s",
                ", ".join(unfinished),
            )

        else:
            logger.info("Telemetry service stopped")

        return unfinished

    def health(self) -> ServiceHealth:
        with self._lock:
            state = self._state

            started_at = self._started_at

            started = self._started_monotonic

            stopped = self._stopped_monotonic

        workers = self.scheduler.health()

        uptime = 0.0

        if started is not None:
            end = stopped if stopped is not None else time.monotonic()

            uptime = max(0.0, end - started)

        return ServiceHealth(
            timestamp=datetime.now(UTC),
            state=state,
            started_at=started_at,
            uptime_seconds=uptime,
            total_workers=len(workers),
            healthy_workers=sum(
                worker.last_success_at is not None and worker.consecutive_failures == 0
                for worker in workers
            ),
            degraded_workers=sum(worker.consecutive_failures > 0 for worker in workers),
            active_workers=self.scheduler.active_count(),
            total_records_written=sum(worker.records_written for worker in workers),
            workers=workers,
        )
