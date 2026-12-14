import csv
import time
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from wintrace.tracing.models import (
    TraceAnalysis,
    TraceEventFrequency,
)


def detect_encoding(path: Path) -> str:
    with path.open("rb") as file:
        prefix = file.read(4)

    if prefix.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"

    return "utf-8-sig"


def normalize_header(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


def find_column(
    headers: Sequence[str],
    candidates: tuple[str, ...],
) -> str | None:
    normalized = {normalize_header(header): header for header in headers}

    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]

    return None


def frequencies(
    counts: Counter[str],
    total: int,
) -> list[TraceEventFrequency]:
    if total == 0:
        return []

    return [
        TraceEventFrequency(
            name=name,
            count=count,
            percentage=round(count / total * 100, 4),
        )
        for name, count in counts.most_common()
    ]


class TraceAnalyzer:
    """Analyzes trace CSV files without loading all rows into memory."""

    def analyze(
        self,
        path: Path,
    ) -> TraceAnalysis:
        started = time.monotonic()

        if not path.is_file():
            raise FileNotFoundError(path)

        provider_counts: Counter[str] = Counter()
        event_counts: Counter[str] = Counter()

        total_events = 0
        warnings: list[str] = []

        with path.open(
            encoding=detect_encoding(path),
            errors="replace",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            headers = reader.fieldnames

            if not headers:
                raise ValueError("Trace CSV has no headers")

            provider_column = find_column(
                headers,
                (
                    "providername",
                    "provider",
                    "eventname",
                    "eventguid",
                ),
            )

            event_column = find_column(
                headers,
                (
                    "eventtype",
                    "eventid",
                    "opcode",
                    "type",
                    "eventname",
                ),
            )

            if provider_column is None:
                warnings.append("Provider column unavailable")

            elif normalize_header(provider_column) in {
                "eventname",
                "eventguid",
            }:
                warnings.append(
                    "Provider grouping uses event identity "
                    "because a dedicated provider column is absent"
                )

            if event_column is None:
                warnings.append("Event type column unavailable")

            if provider_column is None and event_column is None:
                raise ValueError("Unsupported trace CSV schema")

            for row in reader:
                if not any(value and str(value).strip() for value in row.values()):
                    continue

                total_events += 1

                provider = row.get(provider_column) if provider_column is not None else None

                event_type = row.get(event_column) if event_column is not None else None

                provider_name = (provider or "Unknown").strip() or "Unknown"

                event_name = (event_type or "Unknown").strip() or "Unknown"

                provider_counts[provider_name] += 1

                event_counts[f"{provider_name} / {event_name}"] += 1

        if total_events == 0:
            warnings.append("Trace contains no event rows")

        return TraceAnalysis(
            timestamp=datetime.now(UTC),
            source_file=str(path),
            source_size_bytes=path.stat().st_size,
            total_events=total_events,
            unique_event_types=len(event_counts),
            provider_counts=frequencies(provider_counts, total_events),
            event_type_counts=frequencies(event_counts, total_events),
            analysis_duration_ms=(time.monotonic() - started) * 1000,
            warnings=warnings,
        )
