import subprocess
from pathlib import Path


class TraceCommandError(RuntimeError):
    """Raised when a Windows tracing command fails."""


def run_trace_command(
    arguments: list[str],
    timeout: float = 120.0,
) -> str:
    if not arguments:
        raise ValueError("A command is required")

    executable = Path(arguments[0]).name.casefold()

    if executable not in {"wpr.exe", "tracerpt.exe"}:
        raise ValueError("Unsupported tracing executable")

    try:
        result = subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    except subprocess.TimeoutExpired as error:
        raise TraceCommandError(f"{executable} timed out") from error

    except subprocess.CalledProcessError as error:
        details = " ".join(
            part.strip()
            for part in (
                error.stdout or "",
                error.stderr or "",
            )
            if part.strip()
        )

        raise TraceCommandError(f"{executable} failed: {details}") from error

    except OSError as error:
        raise TraceCommandError(f"Could not execute {executable}: {error}") from error

    return result.stdout.strip()
