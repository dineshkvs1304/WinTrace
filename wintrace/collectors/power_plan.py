import re
import subprocess

from wintrace.collectors.hardware_models import PowerPlan


class PowerPlanError(RuntimeError):
    """Raised when the active power plan cannot be read."""


def parse_power_plan(output: str) -> PowerPlan:
    pattern = (
        r"([0-9a-fA-F]{8}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{12})"
        r"\s*\((.+)\)"
    )

    match = re.search(pattern, output)

    if match is None:
        raise PowerPlanError("Could not parse active Windows power plan")

    return PowerPlan(
        guid=match.group(1).lower(),
        name=match.group(2).strip(),
    )


def get_active_power_plan() -> PowerPlan:
    try:
        result = subprocess.run(
            ["powercfg.exe", "/getactivescheme"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    except (
        OSError,
        subprocess.TimeoutExpired,
        subprocess.CalledProcessError,
    ) as error:
        raise PowerPlanError("Could not read active Windows power plan") from error

    return parse_power_plan(result.stdout)
