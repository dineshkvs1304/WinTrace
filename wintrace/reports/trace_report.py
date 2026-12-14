import json
from pathlib import Path

from wintrace.tracing.models import (
    CpuExperimentResult,
    TraceAnalysis,
)


def export_trace_report(
    analysis: TraceAnalysis,
    path: Path,
    experiment: CpuExperimentResult | None = None,
) -> Path:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "analysis": analysis.model_dump(mode="json"),
        "experiment": (experiment.model_dump(mode="json") if experiment is not None else None),
    }

    path.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )

    return path
