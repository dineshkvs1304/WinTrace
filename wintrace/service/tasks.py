import logging

from wintrace.collectors.events import EventCollector
from wintrace.collectors.hardware import HardwareCollector
from wintrace.collectors.power import PowerCollector
from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.service.config import ServiceSettings
from wintrace.storage.store import TelemetryStore

logger = logging.getLogger(__name__)


class CollectorTasks:
    def __init__(
        self,
        store: TelemetryStore,
        config: ServiceSettings,
    ) -> None:
        self.store = store
        self.config = config

        self._system: SystemCollector | None = None
        self._processes: ProcessCollector | None = None

    def collect_system(self) -> int:
        if self._system is None:
            self._system = SystemCollector()

        snapshot = self._system.collect()

        self.store.system.insert(snapshot)

        return 1

    def collect_processes(self) -> int:
        if self._processes is None:
            self._processes = ProcessCollector()

        snapshot = self._processes.collect()

        self.store.devices.insert_processes(snapshot)

        return 1

    def collect_power(self) -> int:
        snapshot = PowerCollector().collect()

        self.store.devices.insert_power(snapshot)

        for warning in snapshot.warnings:
            logger.warning(
                "Power collection: %s",
                warning,
            )

        return 1

    def collect_hardware(self) -> int:
        snapshot = HardwareCollector().collect()

        self.store.devices.insert_hardware(snapshot)

        for warning in snapshot.warnings:
            logger.warning(
                "Hardware collection: %s",
                warning,
            )

        return 1

    def collect_events(self) -> int:
        collection = EventCollector().collect(
            hours=self.config.event_window_hours,
            limit_per_channel=(self.config.event_limit_per_channel),
        )

        inserted = self.store.events.insert_many(collection.events)

        for warning in collection.warnings:
            logger.warning(
                "Event collection: %s",
                warning,
            )

        if collection.channels and (len(collection.failed_channels) == len(collection.channels)):
            raise RuntimeError("All Windows Event Log channels failed")

        return inserted

    def purge_expired(self) -> int:
        result = self.store.maintenance.purge_expired(retention_days=settings.retention_days)

        logger.info(
            "Retention cleanup removed %d records",
            result.total_deleted,
        )

        return 0
