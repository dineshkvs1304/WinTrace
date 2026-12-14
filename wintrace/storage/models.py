from datetime import datetime

from pydantic import BaseModel, Field


class DatabaseStatistics(BaseModel):
    database_path: str

    schema_version: int = Field(ge=0)

    database_size_bytes: int = Field(ge=0)
    wal_size_bytes: int = Field(ge=0)

    journal_mode: str

    table_counts: dict[str, int]

    total_records: int = Field(ge=0)


class SystemHistoryPoint(BaseModel):
    timestamp: datetime

    cpu_percent: float
    memory_percent: float

    memory_used_bytes: int
    process_count: int

    disk_read_bps: float | None
    disk_write_bps: float | None

    network_sent_bps: float | None
    network_received_bps: float | None


class SystemAggregate(BaseModel):
    sample_count: int = Field(ge=0)

    average_cpu: float | None = None
    minimum_cpu: float | None = None
    maximum_cpu: float | None = None

    average_memory: float | None = None
    minimum_memory: float | None = None
    maximum_memory: float | None = None


class RetentionResult(BaseModel):
    cutoff: datetime

    deleted_records: dict[str, int]

    total_deleted: int = Field(ge=0)
