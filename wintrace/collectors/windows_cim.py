import json
import re
import subprocess
from typing import Any


class WindowsQueryError(RuntimeError):
    """Raised when a Windows management query fails."""


def run_powershell(
    command: str,
    timeout: float = 20.0,
) -> str:
    script = (
        "$ErrorActionPreference = 'Stop'; "
        "[Console]::OutputEncoding = "
        "[System.Text.UTF8Encoding]::new($false); " + command
    )

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    except subprocess.TimeoutExpired as error:
        raise WindowsQueryError("Windows management query timed out") from error

    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip()

        raise WindowsQueryError(detail or "Windows management query failed") from error

    except OSError as error:
        raise WindowsQueryError(f"Could not launch PowerShell: {error}") from error

    return result.stdout.strip()


class CimClient:
    def __init__(self, timeout: float = 20.0) -> None:
        self.timeout = timeout

    def query(
        self,
        class_name: str,
        properties: tuple[str, ...],
        namespace: str = "root/cimv2",
    ) -> list[dict[str, Any]]:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", class_name):
            raise ValueError("Invalid CIM class name")

        if not re.fullmatch(r"[A-Za-z0-9_/]+", namespace):
            raise ValueError("Invalid CIM namespace")

        if not properties:
            raise ValueError("At least one property is required")

        for property_name in properties:
            if not re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]*",
                property_name,
            ):
                raise ValueError("Invalid CIM property name")

        selected = ",".join(properties)

        command = (
            f"$items = @(Get-CimInstance "
            f"-Namespace '{namespace}' "
            f"-ClassName '{class_name}' | "
            f"Select-Object -Property {selected}); "
            "ConvertTo-Json -InputObject $items "
            "-Depth 4 -Compress"
        )

        output = run_powershell(
            command,
            timeout=self.timeout,
        )

        try:
            payload = json.loads(output)

        except json.JSONDecodeError as error:
            raise WindowsQueryError("Invalid JSON returned by CIM query") from error

        if not isinstance(payload, list):
            raise WindowsQueryError("Unexpected CIM response structure")

        if not all(isinstance(item, dict) for item in payload):
            raise WindowsQueryError("Invalid CIM response records")

        return payload
