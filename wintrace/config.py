from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Local application settings."""

    model_config = SettingsConfigDict(
        env_prefix="WINTRACE_",
        env_file=PROJECT_ROOT / ".env",
        extra="ignore",
    )

    app_name: str = "WinTrace"
    host: str = "127.0.0.1"
    port: int = Field(default=8080, ge=1024, le=65535)

    sample_interval_seconds: float = Field(default=2.0, ge=0.5, le=60)
    retention_days: int = Field(default=7, ge=1, le=365)
    process_limit: int = Field(default=20, ge=1, le=500)

    cpu_warning_percent: float = Field(default=85.0, ge=0, le=100)
    memory_warning_percent: float = Field(default=85.0, ge=0, le=100)
    disk_warning_percent: float = Field(default=90.0, ge=0, le=100)

    data_dir: Path = PROJECT_ROOT / "data"
    log_dir: Path = PROJECT_ROOT / "logs"

    @property
    def database_path(self) -> Path:
        return self.data_dir / "wintrace.db"

    @property
    def trace_dir(self) -> Path:
        return self.data_dir / "traces"

    @property
    def report_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def benchmark_dir(self) -> Path:
        return self.data_dir / "benchmarks"

    def prepare_directories(self) -> None:
        directories = (
            self.data_dir,
            self.log_dir,
            self.trace_dir,
            self.report_dir,
            self.benchmark_dir,
        )

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
