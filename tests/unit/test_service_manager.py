from unittest.mock import MagicMock, patch

import pytest

from wintrace.service.config import ServiceSettings
from wintrace.service.manager import TelemetryService
from wintrace.storage.store import TelemetryStore


def system_only_config() -> ServiceSettings:
    return ServiceSettings(
        _env_file=None,
        enable_processes=False,
        enable_power=False,
        enable_events=False,
        enable_hardware=False,
        enable_retention=False,
    )


def test_initial_state(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    health = service.health()

    assert health.state == "created"

    assert health.total_workers == 1

    assert health.active_workers == 0


def test_default_workers(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        ServiceSettings(_env_file=None),
    )

    assert service.health().total_workers == 6


def test_service_start_stop(
    store: TelemetryStore,
) -> None:
    with patch("wintrace.service.manager.CollectorTasks") as tasks:
        tasks.return_value.collect_system.return_value = 1

        service = TelemetryService(
            store,
            system_only_config(),
        )

        service.start()

        try:
            assert service.health().state == "running"

        finally:
            assert service.stop() == []

        assert service.health().state == "stopped"


def test_duplicate_service_start(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    service.scheduler = MagicMock()

    service.start()

    with pytest.raises(RuntimeError):
        service.start()


def test_stop_before_start(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    assert service.stop() == []

    assert service.health().state == "stopped"


def test_repeated_stop(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    assert service.stop() == []

    assert service.stop() == []


def test_service_restart_rejected(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    service.stop()

    with pytest.raises(RuntimeError):
        service.start()


def test_shutdown_incomplete(
    store: TelemetryStore,
) -> None:
    service = TelemetryService(
        store,
        system_only_config(),
    )

    service.scheduler = MagicMock()

    service.scheduler.stop.return_value = ["system"]

    assert service.stop() == ["system"]

    service.scheduler.stop.return_value = []

    assert service.stop() == []
