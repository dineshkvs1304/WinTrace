import threading
import time
from datetime import UTC, datetime, timedelta

from wintrace.collectors.models import TelemetrySnapshot
from wintrace.service.config import ServiceSettings
from wintrace.service.manager import TelemetryService
from wintrace.service.scheduler import Scheduler
from wintrace.storage.store import TelemetryStore


def test_continuous_system_persistence(
    store: TelemetryStore,
) -> None:
    config = ServiceSettings(
        _env_file=None,
        system_interval=0.5,
        enable_processes=False,
        enable_power=False,
        enable_events=False,
        enable_hardware=False,
        enable_retention=False,
    )

    service = TelemetryService(
        store,
        config,
    )

    service.start()

    try:
        deadline = time.monotonic() + 10

        while store.system.count() < 3:
            if time.monotonic() >= deadline:
                break

            time.sleep(0.1)

        assert store.system.count() >= 3

    finally:
        assert service.stop() == []

    assert service.health().active_workers == 0

    assert store.database.integrity_check()


def test_worker_failure_recovery() -> None:
    attempts = 0

    recovered = threading.Event()

    def task() -> int:
        nonlocal attempts

        attempts += 1

        if attempts <= 2:
            raise RuntimeError("Temporary failure")

        recovered.set()

        return 1

    scheduler = Scheduler(
        retry_base=0.01,
        retry_max=0.1,
    )

    scheduler.register(
        "recovery",
        task,
        1.0,
    )

    scheduler.start()

    try:
        assert recovered.wait(5)

    finally:
        assert scheduler.stop(5) == []

    health = scheduler.health()[0]

    assert health.failed_runs == 2

    assert health.successful_runs >= 1

    assert health.consecutive_failures == 0


def test_no_overlapping_execution() -> None:
    lock = threading.Lock()

    active = 0

    maximum_active = 0

    completed = 0

    ready = threading.Event()

    def task() -> int:
        nonlocal active
        nonlocal maximum_active
        nonlocal completed

        with lock:
            active += 1

            maximum_active = max(
                maximum_active,
                active,
            )

        time.sleep(0.05)

        with lock:
            active -= 1

            completed += 1

            if completed >= 3:
                ready.set()

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "slow-task",
        task,
        0.01,
    )

    scheduler.start()

    try:
        assert ready.wait(5)

    finally:
        assert scheduler.stop(5) == []

    assert maximum_active == 1


def test_independent_failure_isolation() -> None:
    successful = threading.Event()

    def failed_task() -> int:
        raise RuntimeError("Isolated collector failure")

    def healthy_task() -> int:
        successful.set()

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "failed",
        failed_task,
        1.0,
    )

    scheduler.register(
        "healthy",
        healthy_task,
        1.0,
    )

    scheduler.start()

    try:
        assert successful.wait(5)

    finally:
        assert scheduler.stop(5) == []

    health = {item.name: item for item in scheduler.health()}

    assert health["healthy"].successful_runs >= 1


def test_scheduled_retention(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    now = datetime.now(UTC)

    expired = telemetry_snapshot.model_copy(update={"timestamp": now - timedelta(days=10)})

    recent = telemetry_snapshot.model_copy(update={"timestamp": now})

    store.system.insert_many(
        [
            expired,
            recent,
        ]
    )

    completed = threading.Event()

    def cleanup() -> int:
        store.maintenance.purge_expired(
            retention_days=7,
            now=now,
        )

        completed.set()

        return 0

    scheduler = Scheduler()

    scheduler.register(
        "retention",
        cleanup,
        3600.0,
    )

    scheduler.start()

    try:
        assert completed.wait(5)

    finally:
        assert scheduler.stop(5) == []

    assert store.system.count() == 1

    assert store.system.latest() == recent


def test_concurrent_database_workers(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    first = threading.Event()

    second = threading.Event()

    def first_task() -> int:
        store.system.insert(telemetry_snapshot)

        first.set()

        return 1

    def second_task() -> int:
        store.system.insert(telemetry_snapshot)

        second.set()

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "first",
        first_task,
        3600.0,
    )

    scheduler.register(
        "second",
        second_task,
        3600.0,
    )

    scheduler.start()

    try:
        assert first.wait(5)

        assert second.wait(5)

    finally:
        assert scheduler.stop(5) == []

    assert store.system.count() == 2

    assert store.database.integrity_check()
