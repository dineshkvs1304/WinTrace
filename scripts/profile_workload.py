import statistics
import subprocess
import sys
import time

from wintrace.collectors.processes import ProcessCollector
from wintrace.diagnostics.process_ranking import rank_processes


def main() -> None:
    collector = ProcessCollector()

    collector.collect()

    print("===== WINTRACE WORKLOAD PROFILING =====")

    child = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "scripts.cpu_workload",
            "--seconds",
            "10",
        ],
        stdout=subprocess.DEVNULL,
    )

    cpu_samples: list[float] = []
    collection_times: list[float] = []

    started_detected = False
    highest_rank: int | None = None

    try:
        while child.poll() is None:
            snapshot = collector.collect()

            collection_times.append(snapshot.collection_duration_ms)

            if any(item.pid == child.pid for item in snapshot.started_processes):
                started_detected = True

            target = next(
                (item for item in snapshot.processes if item.pid == child.pid),
                None,
            )

            if target is not None and target.cpu_percent is not None:
                cpu_samples.append(target.cpu_percent)

                ranked = rank_processes(
                    snapshot.processes,
                    "cpu",
                    max(1, len(snapshot.processes)),
                )

                rank = next(
                    (index for index, item in enumerate(ranked, 1) if item.pid == child.pid),
                    None,
                )

                if rank is not None:
                    highest_rank = rank if highest_rank is None else min(highest_rank, rank)

                print(f"PID={child.pid} | CPU={target.cpu_percent:.2f}% | Rank={rank}")

            time.sleep(1)

    finally:
        if child.poll() is None:
            child.terminate()

        child.wait(timeout=10)

    final_snapshot = collector.collect()

    exited_detected = any(item.pid == child.pid for item in final_snapshot.exited_processes)

    print("\n===== PROFILING RESULTS =====")

    print(f"Workload PID: {child.pid}")
    print(f"Process start detected: {started_detected}")
    print(f"Process exit detected: {exited_detected}")
    print(f"CPU samples collected: {len(cpu_samples)}")

    if cpu_samples:
        print(f"Peak CPU usage: {max(cpu_samples):.2f}%")
        print(f"Average CPU usage: {statistics.mean(cpu_samples):.2f}%")

    if collection_times:
        print(f"Average collection latency: {statistics.mean(collection_times):.2f} ms")

    print(f"Highest CPU ranking: {highest_rank}")

    if started_detected and exited_detected and cpu_samples:
        print("===== WORKLOAD PROFILING PASSED =====")
    else:
        print("===== WORKLOAD PROFILING INCOMPLETE =====")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
