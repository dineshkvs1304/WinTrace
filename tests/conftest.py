from datetime import UTC, datetime
from pathlib import Path

import pytest

from wintrace.collectors.models import (
    CpuMetrics,
    MemoryMetrics,
    SystemMetrics,
    TelemetrySnapshot,
)
from wintrace.storage.store import TelemetryStore


@pytest.fixture
def store(tmp_path: Path) -> TelemetryStore:
    return TelemetryStore(tmp_path / "test.db")


@pytest.fixture
def telemetry_snapshot() -> TelemetrySnapshot:
    return TelemetrySnapshot(
        timestamp=datetime.now(UTC),
        collection_duration_ms=10.0,
        cpu=CpuMetrics(
            utilization_percent=25.0,
            per_core_percent=[20.0, 30.0],
            physical_cores=2,
            logical_cores=2,
        ),
        memory=MemoryMetrics(
            total_bytes=16000,
            available_bytes=8000,
            used_bytes=8000,
            utilization_percent=50.0,
            swap_total_bytes=1000,
            swap_used_bytes=100,
            swap_percent=10.0,
        ),
        disks=[],
        system=SystemMetrics(
            uptime_seconds=1000,
            process_count=200,
        ),
    )
