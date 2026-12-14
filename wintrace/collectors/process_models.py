from datetime import datetime

from pydantic import BaseModel, Field


class ProcessIdentity(BaseModel):
    pid: int = Field(ge=0)
    name: str
    create_time: float = Field(ge=0)


class ProcessMetrics(ProcessIdentity):
    parent_pid: int | None = None

    cpu_percent: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    memory_bytes: int | None = Field(default=None, ge=0)
    virtual_memory_bytes: int | None = Field(default=None, ge=0)
    memory_percent: float | None = Field(default=None, ge=0, le=100)

    thread_count: int | None = Field(default=None, ge=0)
    handle_count: int | None = Field(default=None, ge=0)

    read_bytes_per_second: float | None = Field(
        default=None,
        ge=0,
    )

    write_bytes_per_second: float | None = Field(
        default=None,
        ge=0,
    )

    status: str | None = None

    @property
    def total_io_bytes_per_second(self) -> float | None:
        if self.read_bytes_per_second is None or self.write_bytes_per_second is None:
            return None

        return self.read_bytes_per_second + self.write_bytes_per_second


class ProcessSnapshot(BaseModel):
    timestamp: datetime

    collection_duration_ms: float = Field(ge=0)

    discovered_processes: int = Field(ge=0)
    collected_processes: int = Field(ge=0)
    inaccessible_processes: int = Field(ge=0)
    vanished_processes: int = Field(ge=0)

    baseline_established: bool

    processes: list[ProcessMetrics]

    started_processes: list[ProcessIdentity] = Field(default_factory=list)

    exited_processes: list[ProcessIdentity] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)
