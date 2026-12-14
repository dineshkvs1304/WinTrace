from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from wintrace.config import PROJECT_ROOT


class ServiceSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="WINTRACE_SERVICE_",
        env_file=PROJECT_ROOT / ".env",
        extra="ignore",
    )

    system_interval: float = Field(default=2.0, ge=0.5, le=3600)

    process_interval: float = Field(default=5.0, ge=1, le=3600)

    power_interval: float = Field(default=30.0, ge=1, le=3600)

    event_interval: float = Field(default=300.0, ge=5, le=86400)

    hardware_interval: float = Field(default=3600.0, ge=10, le=86400)

    retention_interval: float = Field(default=3600.0, ge=10, le=86400)

    event_window_hours: int = Field(default=24, ge=1, le=720)

    event_limit_per_channel: int = Field(default=1000, ge=1, le=10000)

    retry_base_seconds: float = Field(default=2.0, ge=0.1, le=60)

    retry_max_seconds: float = Field(default=120.0, ge=1, le=3600)

    shutdown_timeout: float = Field(default=120.0, ge=1, le=600)

    enable_processes: bool = True
    enable_power: bool = True
    enable_events: bool = True
    enable_hardware: bool = True
    enable_retention: bool = True


service_settings = ServiceSettings()
