from datetime import datetime

from pydantic import BaseModel, Field


class CpuMetrics(BaseModel):
    utilization_percent: float = Field(ge=0, le=100)
    per_core_percent: list[float]

    physical_cores: int | None = None
    logical_cores: int | None = None

    current_frequency_mhz: float | None = None
    min_frequency_mhz: float | None = None
    max_frequency_mhz: float | None = None


class MemoryMetrics(BaseModel):
    total_bytes: int = Field(gt=0)
    available_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    utilization_percent: float = Field(ge=0, le=100)

    swap_total_bytes: int = Field(ge=0)
    swap_used_bytes: int = Field(ge=0)
    swap_percent: float = Field(ge=0, le=100)


class DiskPartitionMetrics(BaseModel):
    device: str
    mountpoint: str
    filesystem: str

    total_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    free_bytes: int = Field(ge=0)
    utilization_percent: float = Field(ge=0, le=100)


class DiskIoMetrics(BaseModel):
    read_bytes_per_second: float = Field(ge=0)
    write_bytes_per_second: float = Field(ge=0)

    reads_per_second: float = Field(ge=0)
    writes_per_second: float = Field(ge=0)


class NetworkMetrics(BaseModel):
    sent_bytes_per_second: float = Field(ge=0)
    received_bytes_per_second: float = Field(ge=0)

    sent_packets_per_second: float = Field(ge=0)
    received_packets_per_second: float = Field(ge=0)

    receive_errors: int = Field(ge=0)
    send_errors: int = Field(ge=0)

    dropped_incoming_packets: int = Field(ge=0)
    dropped_outgoing_packets: int = Field(ge=0)


class SystemMetrics(BaseModel):
    uptime_seconds: float = Field(ge=0)
    process_count: int = Field(ge=0)


class TelemetrySnapshot(BaseModel):
    timestamp: datetime
    collection_duration_ms: float = Field(ge=0)
    rate_interval_seconds: float | None = Field(default=None, gt=0)

    cpu: CpuMetrics
    memory: MemoryMetrics

    disks: list[DiskPartitionMetrics]

    disk_io: DiskIoMetrics | None = None
    network: NetworkMetrics | None = None

    system: SystemMetrics

    warnings: list[str] = Field(default_factory=list)
