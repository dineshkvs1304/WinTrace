from pathlib import Path

from wintrace.storage.database import Database
from wintrace.storage.device_repository import DeviceRepository
from wintrace.storage.event_repository import EventRepository
from wintrace.storage.maintenance import DatabaseMaintenance
from wintrace.storage.system_repository import SystemRepository
from wintrace.storage.trace_repository import TraceRepository


class TelemetryStore:
    """Provides access to WinTrace persistence operations."""

    def __init__(
        self,
        path: Path | None = None,
    ) -> None:
        self.database = Database(path)

        self.database.initialize()

        self.system = SystemRepository(self.database)

        self.devices = DeviceRepository(self.database)

        self.events = EventRepository(self.database)

        self.traces = TraceRepository(self.database)

        self.maintenance = DatabaseMaintenance(self.database)
