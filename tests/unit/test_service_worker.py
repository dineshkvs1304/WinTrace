import threading
from unittest.mock import MagicMock

import pytest

from wintrace.service.worker import PeriodicWorker


def test_initial_health() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: 1,
        1.0,
    )

    health = worker.health()

    assert health.state == "idle"
    assert health.total_runs == 0
    assert health.records_written == 0


def test_invalid_interval() -> None:
    with pytest.raises(ValueError):
        PeriodicWorker(
            "test",
            lambda: 1,
            0,
        )


def test_successful_execution() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: 3,
        1.0,
    )

    assert worker._execute() == 1.0

    health = worker.health()

    assert health.total_runs == 1
    assert health.successful_runs == 1
    assert health.records_written == 3
    assert health.last_success_at is not None


def test_failed_execution() -> None:
    task = MagicMock(side_effect=RuntimeError("failure"))

    worker = PeriodicWorker(
        "test",
        task,
        1.0,
    )

    assert worker._execute() == 2.0

    health = worker.health()

    assert health.failed_runs == 1
    assert health.consecutive_failures == 1
    assert health.state == "backoff"
    assert health.last_error is not None


def test_recovery() -> None:
    task = MagicMock(
        side_effect=[
            RuntimeError("failure"),
            2,
        ]
    )

    worker = PeriodicWorker(
        "test",
        task,
        1.0,
    )

    worker._execute()
    worker._execute()

    health = worker.health()

    assert health.failed_runs == 1
    assert health.successful_runs == 1
    assert health.consecutive_failures == 0
    assert health.last_error is None


def test_negative_record_count() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: -1,
        1.0,
    )

    worker._execute()

    assert worker.health().failed_runs == 1


def test_health_is_copy() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: 1,
        1.0,
    )

    health = worker.health()

    health.total_runs = 999

    assert worker.health().total_runs == 0


def test_worker_start_stop() -> None:
    executed = threading.Event()

    def task() -> int:
        executed.set()

        return 1

    worker = PeriodicWorker(
        "test",
        task,
        1.0,
    )

    worker.start()

    try:
        assert executed.wait(5)

    finally:
        worker.request_stop()

        assert worker.join(5)

    assert not worker.is_alive()

    assert worker.health().state == "stopped"


def test_duplicate_start() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: 1,
        1.0,
    )

    worker.start()

    try:
        with pytest.raises(RuntimeError):
            worker.start()

    finally:
        worker.request_stop()

        assert worker.join(5)


def test_join_before_start() -> None:
    worker = PeriodicWorker(
        "test",
        lambda: 1,
        1.0,
    )

    assert worker.join(1)

    assert not worker.is_alive()


def test_shutdown_interrupts_wait() -> None:
    executed = threading.Event()

    def task() -> int:
        executed.set()

        return 1

    worker = PeriodicWorker(
        "test",
        task,
        3600.0,
    )

    worker.start()

    try:
        assert executed.wait(5)

    finally:
        worker.request_stop()

        assert worker.join(2)


def test_backoff_increases() -> None:
    task = MagicMock(side_effect=RuntimeError("failure"))

    worker = PeriodicWorker(
        "test",
        task,
        1.0,
    )

    assert worker._execute() == 2.0

    assert worker._execute() == 4.0

    assert worker._execute() == 8.0
