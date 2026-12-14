from unittest.mock import MagicMock, patch

import pytest

from wintrace.service.config import ServiceSettings
from wintrace.service.tasks import CollectorTasks


@pytest.fixture
def tasks() -> CollectorTasks:
    return CollectorTasks(
        MagicMock(),
        ServiceSettings(_env_file=None),
    )


def test_system_task(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.SystemCollector") as collector:
        assert tasks.collect_system() == 1

        collector.return_value.collect.assert_called_once()


def test_system_collector_reused(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.SystemCollector") as collector:
        tasks.collect_system()

        tasks.collect_system()

        collector.assert_called_once()

        assert collector.return_value.collect.call_count == 2


def test_process_task(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.ProcessCollector") as collector:
        assert tasks.collect_processes() == 1

        collector.return_value.collect.assert_called_once()


def test_power_task(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.PowerCollector") as collector:
        collector.return_value.collect.return_value.warnings = []

        assert tasks.collect_power() == 1


def test_hardware_task(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.HardwareCollector") as collector:
        collector.return_value.collect.return_value.warnings = []

        assert tasks.collect_hardware() == 1


def test_event_task() -> None:
    store = MagicMock()

    store.events.insert_many.return_value = 5

    tasks = CollectorTasks(
        store,
        ServiceSettings(_env_file=None),
    )

    with patch("wintrace.service.tasks.EventCollector") as collector:
        collection = collector.return_value.collect.return_value

        collection.events = []
        collection.warnings = []
        collection.channels = ["System", "Application"]
        collection.failed_channels = []

        assert tasks.collect_events() == 5


def test_failed_event_channels(
    tasks: CollectorTasks,
) -> None:
    with patch("wintrace.service.tasks.EventCollector") as collector:
        collection = collector.return_value.collect.return_value

        collection.events = []
        collection.warnings = []
        collection.channels = ["System"]
        collection.failed_channels = ["System"]

        with pytest.raises(RuntimeError):
            tasks.collect_events()


def test_retention_task() -> None:
    store = MagicMock()

    store.maintenance.purge_expired.return_value.total_deleted = 10

    tasks = CollectorTasks(
        store,
        ServiceSettings(_env_file=None),
    )

    assert tasks.purge_expired() == 0

    store.maintenance.purge_expired.assert_called_once()
