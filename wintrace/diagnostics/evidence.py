import math
import statistics
from dataclasses import dataclass

from wintrace.diagnostics.models import DiagnosticEvidence


@dataclass(frozen=True)
class SustainedEvidence:
    average: float
    minimum: float
    maximum: float
    sample_count: int
    matching_samples: int
    matching_fraction: float
    sustained: bool


def evaluate_sustained(
    values: list[float],
    threshold: float,
    minimum_samples: int = 5,
    required_fraction: float = 0.8,
    direction: str = "above",
) -> SustainedEvidence | None:
    if minimum_samples < 1:
        raise ValueError("Minimum samples must be positive")

    if not 0 < required_fraction <= 1:
        raise ValueError("Required fraction must be within 0 and 1")

    if direction not in {"above", "below"}:
        raise ValueError("Unsupported comparison direction")

    if not math.isfinite(threshold):
        raise ValueError("Threshold must be finite")

    valid = [value for value in values if math.isfinite(value)]

    if len(valid) < minimum_samples:
        return None

    if direction == "above":
        matching = sum(value >= threshold for value in valid)
    else:
        matching = sum(value <= threshold for value in valid)

    fraction = matching / len(valid)

    return SustainedEvidence(
        average=statistics.mean(valid),
        minimum=min(valid),
        maximum=max(valid),
        sample_count=len(valid),
        matching_samples=matching,
        matching_fraction=fraction,
        sustained=fraction >= required_fraction,
    )


def build_evidence(
    metric: str,
    result: SustainedEvidence,
    threshold: float,
    unit: str,
) -> DiagnosticEvidence:
    return DiagnosticEvidence(
        metric=metric,
        observed_value=round(result.average, 3),
        threshold=threshold,
        unit=unit,
        sample_count=result.sample_count,
        matching_samples=result.matching_samples,
        matching_fraction=round(result.matching_fraction, 4),
    )
