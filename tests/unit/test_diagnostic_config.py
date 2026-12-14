import pytest
from pydantic import ValidationError

from wintrace.diagnostics.config import DiagnosticConfig


def test_default_config() -> None:
    config = DiagnosticConfig()

    assert config.minimum_samples == 5
    assert config.sustained_fraction == 0.8


@pytest.mark.parametrize(
    "updates",
    [
        {"minimum_samples": 1},
        {"minimum_duration_seconds": 0},
        {"sustained_fraction": 1.1},
        {"cpu_warning": 99, "cpu_critical": 90},
        {"memory_warning": 99, "memory_critical": 90},
        {"disk_warning": 99, "disk_critical": 90},
        {"battery_warning": 10, "battery_critical": 20},
        {"maximum_sample_gap_seconds": 0},
    ],
)
def test_invalid_config(
    updates: dict[str, float],
) -> None:
    with pytest.raises(ValidationError):
        DiagnosticConfig.model_validate(updates)


def test_custom_config() -> None:
    config = DiagnosticConfig(
        cpu_warning=70,
        cpu_critical=90,
    )

    assert config.cpu_warning == 70
