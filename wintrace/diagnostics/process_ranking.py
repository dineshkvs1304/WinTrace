from collections.abc import Callable
from typing import Literal

from wintrace.collectors.process_models import ProcessMetrics

RankingMetric = Literal[
    "cpu",
    "memory",
    "io",
    "threads",
    "handles",
]


def rank_processes(
    processes: list[ProcessMetrics],
    metric: RankingMetric,
    limit: int = 10,
) -> list[ProcessMetrics]:
    if limit < 1:
        raise ValueError("Limit must be positive")

    selectors: dict[
        RankingMetric,
        Callable[[ProcessMetrics], float | int | None],
    ] = {
        "cpu": lambda process: process.cpu_percent,
        "memory": lambda process: process.memory_bytes,
        "io": lambda process: process.total_io_bytes_per_second,
        "threads": lambda process: process.thread_count,
        "handles": lambda process: process.handle_count,
    }

    selector = selectors[metric]

    ranked: list[tuple[float | int, ProcessMetrics]] = []

    for process in processes:
        value = selector(process)

        if value is not None:
            ranked.append((value, process))

    ranked.sort(key=lambda item: (-item[0], item[1].pid))

    return [process for _, process in ranked[:limit]]
