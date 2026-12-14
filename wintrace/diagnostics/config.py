from pydantic import BaseModel, Field, model_validator

from wintrace.config import settings


class DiagnosticConfig(BaseModel):
    minimum_samples: int = Field(default=5, ge=3)

    minimum_duration_seconds: float = Field(default=8.0, gt=0)

    sustained_fraction: float = Field(default=0.8, gt=0.5, le=1)

    maximum_sample_gap_seconds: float = Field(default=10.0, gt=0)

    cpu_warning: float = Field(default=settings.cpu_warning_percent, ge=0, le=100)

    cpu_critical: float = Field(default=95.0, ge=0, le=100)

    memory_warning: float = Field(default=settings.memory_warning_percent, ge=0, le=100)

    memory_critical: float = Field(default=95.0, ge=0, le=100)

    available_memory_warning_mib: float = Field(default=1024.0, gt=0)

    disk_warning: float = Field(default=settings.disk_warning_percent, ge=0, le=100)

    disk_critical: float = Field(default=97.0, ge=0, le=100)

    disk_activity_mib_per_second: float = Field(default=50.0, gt=0)

    battery_warning: float = Field(default=20.0, ge=0, le=100)

    battery_critical: float = Field(default=10.0, ge=0, le=100)

    process_cpu_threshold: float = Field(default=10.0, ge=0, le=100)

    process_memory_threshold_mib: float = Field(default=500.0, gt=0)

    correlation_window_seconds: float = Field(default=15.0, gt=0)

    maximum_related_processes: int = Field(default=5, ge=1, le=20)

    @model_validator(mode="after")
    def validate_thresholds(self) -> "DiagnosticConfig":
        for warning, critical in (
            (self.cpu_warning, self.cpu_critical),
            (self.memory_warning, self.memory_critical),
            (self.disk_warning, self.disk_critical),
        ):
            if critical < warning:
                raise ValueError("Critical threshold cannot be below warning")

        if self.battery_critical > self.battery_warning:
            raise ValueError("Critical battery threshold cannot exceed warning")

        return self
