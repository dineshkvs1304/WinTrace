from datetime import datetime

from pydantic import BaseModel, Field


class DeviceInformation(BaseModel):
    manufacturer: str | None = None
    model: str | None = None
    architecture: str | None = None
    operating_system: str | None = None
    os_version: str | None = None
    os_build: str | None = None
    total_memory_bytes: int | None = None


class ProcessorInformation(BaseModel):
    name: str | None = None
    manufacturer: str | None = None
    physical_cores: int | None = None
    logical_processors: int | None = None
    max_clock_mhz: int | None = None
    current_clock_mhz: int | None = None
    l2_cache_kib: int | None = None
    l3_cache_kib: int | None = None


class MemoryModule(BaseModel):
    manufacturer: str | None = None
    capacity_bytes: int | None = None
    speed_mhz: int | None = None
    configured_speed_mhz: int | None = None
    device_locator: str | None = None
    memory_type: int | None = None


class StorageDevice(BaseModel):
    model: str | None = None
    interface_type: str | None = None
    media_type: str | None = None
    capacity_bytes: int | None = None
    status: str | None = None


class GraphicsDevice(BaseModel):
    name: str | None = None
    driver_version: str | None = None
    status: str | None = None


class BiosInformation(BaseModel):
    manufacturer: str | None = None
    version: str | None = None


class BatteryHealth(BaseModel):
    instance_name: str | None = None

    design_capacity_mwh: int | None = Field(default=None, gt=0)

    full_charge_capacity_mwh: int | None = Field(default=None, gt=0)

    cycle_count: int | None = Field(default=None, ge=0)

    health_percent: float | None = Field(default=None, ge=0)

    wear_percent: float | None = Field(default=None, ge=0, le=100)


class BatteryTelemetry(BaseModel):
    available: bool

    charge_percent: float | None = Field(default=None, ge=0, le=100)

    plugged_in: bool | None = None

    remaining_seconds: int | None = Field(default=None, ge=0)

    charging: bool | None = None
    discharging: bool | None = None

    voltage_mv: int | None = Field(default=None, gt=0)

    charge_rate_mw: int | None = Field(default=None, ge=0)

    discharge_rate_mw: int | None = Field(default=None, ge=0)

    remaining_capacity_mwh: int | None = Field(default=None, ge=0)


class PowerPlan(BaseModel):
    guid: str
    name: str


class HardwareSnapshot(BaseModel):
    timestamp: datetime
    collection_duration_ms: float = Field(ge=0)

    device: DeviceInformation

    processors: list[ProcessorInformation]
    memory_modules: list[MemoryModule]
    storage_devices: list[StorageDevice]
    graphics_devices: list[GraphicsDevice]

    bios: BiosInformation | None = None

    battery_health: list[BatteryHealth] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)


class PowerSnapshot(BaseModel):
    timestamp: datetime
    collection_duration_ms: float = Field(ge=0)

    battery: BatteryTelemetry
    active_power_plan: PowerPlan | None = None

    warnings: list[str] = Field(default_factory=list)
