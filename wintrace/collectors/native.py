import json
import subprocess
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from wintrace.config import PROJECT_ROOT

NATIVE_EXECUTABLE = PROJECT_ROOT / "native" / "bin" / "wintrace-native.exe"


class NativeCollectorError(RuntimeError):
    """Raised when the native collector cannot return valid metrics."""


class NativeMetrics(BaseModel):
    cpu_percent: float = Field(ge=0, le=100)

    total_memory_bytes: int = Field(gt=0)
    available_memory_bytes: int = Field(ge=0)

    total_virtual_bytes: int = Field(gt=0)
    available_virtual_bytes: int = Field(ge=0)

    memory_load_percent: int = Field(ge=0, le=100)

    uptime_ms: int = Field(ge=0)

    logical_processors: int = Field(gt=0)
    page_size: int = Field(gt=0)
    architecture: str

    process_count: int = Field(ge=0)
    thread_count: int = Field(ge=0)
    handle_count: int = Field(ge=0)

    battery_percent: int = Field(ge=-1, le=100)
    battery_life_seconds: int = Field(ge=-1)
    ac_line_status: int = Field(ge=-1, le=1)

    @property
    def used_memory_bytes(self) -> int:
        return self.total_memory_bytes - self.available_memory_bytes

    @property
    def uptime_seconds(self) -> float:
        return self.uptime_ms / 1000

    @property
    def is_plugged_in(self) -> bool | None:
        if self.ac_line_status == -1:
            return None

        return self.ac_line_status == 1


class NativeCollector:
    def __init__(
        self,
        executable: Path = NATIVE_EXECUTABLE,
        timeout: float = 5.0,
    ) -> None:
        self.executable = executable
        self.timeout = timeout

    def is_available(self) -> bool:
        return self.executable.is_file()

    def collect(self) -> NativeMetrics:
        if not self.is_available():
            raise NativeCollectorError(f"Native collector not found: {self.executable}")

        try:
            result = subprocess.run(
                [str(self.executable)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=True,
                encoding="utf-8",
            )

        except subprocess.TimeoutExpired as error:
            raise NativeCollectorError("Native collector timed out") from error

        except subprocess.CalledProcessError as error:
            detail = (error.stderr or "").strip()

            raise NativeCollectorError(f"Native collector failed: {detail}") from error

        except OSError as error:
            raise NativeCollectorError(f"Could not start native collector: {error}") from error

        try:
            payload: Any = json.loads(result.stdout)

            return NativeMetrics.model_validate(payload)

        except (json.JSONDecodeError, ValidationError) as error:
            raise NativeCollectorError("Native collector returned invalid metrics") from error
