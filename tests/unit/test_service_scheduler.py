import threading

import pytest

from wintrace.service.scheduler import Scheduler


def test_register_worker() -> None:
    scheduler = Scheduler()

    scheduler.register(
        "system",
        lambda: 1,
        1.0,
    )

    assert len(scheduler.health()) == 1


def test_duplicate_registration() -> None:
    scheduler = Scheduler()

    scheduler.register(
        "system",
        lambda: 1,
        1.0,
    )

    with pytest.raises(ValueError):
        scheduler.register(
            "system",
            lambda: 1,
            1.0,
        )


def test_scheduler_start_stop() -> None:
    executed = threading.Event()

    def task() -> int:
        executed.set()

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "system",
        task,
        1.0,
    )

    scheduler.start()

    try:
        assert executed.wait(5)

        assert scheduler.active_count() == 1

    finally:
        assert scheduler.stop(5) == []

    assert scheduler.active_count() == 0


def test_register_after_start() -> None:
    scheduler = Scheduler()

    scheduler.start()

    try:
        with pytest.raises(RuntimeError):
            scheduler.register(
                "late",
                lambda: 1,
                1.0,
            )

    finally:
        scheduler.stop()


def test_duplicate_scheduler_start() -> None:
    scheduler = Scheduler()

    scheduler.start()

    try:
        with pytest.raises(RuntimeError):
            scheduler.start()

    finally:
        scheduler.stop()


def test_stop_before_start() -> None:
    scheduler = Scheduler()

    assert scheduler.stop() == []


def test_restart_after_stop_rejected() -> None:
    scheduler = Scheduler()

    scheduler.start()

    scheduler.stop()

    with pytest.raises(RuntimeError):
        scheduler.start()


def test_negative_shutdown_timeout() -> None:
    scheduler = Scheduler()

    with pytest.raises(ValueError):
        scheduler.stop(-1)


def test_independent_workers() -> None:
    first = threading.Event()
    second = threading.Event()

    def first_task() -> int:
        first.set()

        return 1

    def second_task() -> int:
        second.set()

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "first",
        first_task,
        1.0,
    )

    scheduler.register(
        "second",
        second_task,
        1.0,
    )

    scheduler.start()

    try:
        assert first.wait(5)

        assert second.wait(5)

    finally:
        assert scheduler.stop(5) == []


def test_shutdown_timeout() -> None:
    started = threading.Event()

    release = threading.Event()

    def blocked_task() -> int:
        started.set()

        release.wait(10)

        return 1

    scheduler = Scheduler()

    scheduler.register(
        "blocked",
        blocked_task,
        1.0,
    )

    scheduler.start()

    try:
        assert started.wait(5)

        assert scheduler.stop(timeout=0) == ["blocked"]

    finally:
        release.set()

        assert scheduler.stop(5) == []
