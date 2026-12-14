from pathlib import Path

import pytest
from pydantic import ValidationError

from wintrace.config import Settings


def test_default_configuration() -> None:
    config = Settings(_env_file=None)

    assert config.app_name == "WinTrace"
    assert config.host == "127.0.0.1"
    assert config.port == 8080
    assert config.sample_interval_seconds == 2.0


def test_database_path(tmp_path: Path) -> None:
    config = Settings(data_dir=tmp_path, _env_file=None)

    assert config.database_path == tmp_path / "wintrace.db"


def test_prepare_directories(tmp_path: Path) -> None:
    config = Settings(
        data_dir=tmp_path / "data",
        log_dir=tmp_path / "logs",
        _env_file=None,
    )

    config.prepare_directories()

    assert config.data_dir.is_dir()
    assert config.log_dir.is_dir()
    assert config.trace_dir.is_dir()
    assert config.report_dir.is_dir()
    assert config.benchmark_dir.is_dir()


def test_invalid_sampling_interval() -> None:
    with pytest.raises(ValidationError):
        Settings(sample_interval_seconds=0, _env_file=None)


def test_invalid_port() -> None:
    with pytest.raises(ValidationError):
        Settings(port=70000, _env_file=None)


def test_invalid_cpu_threshold() -> None:
    with pytest.raises(ValidationError):
        Settings(cpu_warning_percent=110, _env_file=None)


def test_invalid_retention_period() -> None:
    with pytest.raises(ValidationError):
        Settings(retention_days=0, _env_file=None)
