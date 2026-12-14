import pytest
from pydantic import ValidationError

from wintrace.service.config import ServiceSettings


def test_default_configuration() -> None:
    config = ServiceSettings(_env_file=None)

    assert config.system_interval == 2.0

    assert config.process_interval == 5.0

    assert config.power_interval == 30.0


@pytest.mark.parametrize(
    "interval",
    [0, -1, 0.1, 3601],
)
def test_invalid_system_interval(
    interval: float,
) -> None:
    with pytest.raises(ValidationError):
        ServiceSettings(
            _env_file=None,
            system_interval=interval,
        )


def test_disable_collectors() -> None:
    config = ServiceSettings(
        _env_file=None,
        enable_events=False,
        enable_hardware=False,
    )

    assert not config.enable_events

    assert not config.enable_hardware


def test_invalid_event_window() -> None:
    with pytest.raises(ValidationError):
        ServiceSettings(
            _env_file=None,
            event_window_hours=0,
        )


def test_invalid_shutdown_timeout() -> None:
    with pytest.raises(ValidationError):
        ServiceSettings(
            _env_file=None,
            shutdown_timeout=0,
        )
