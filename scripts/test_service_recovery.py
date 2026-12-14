import threading
import time

from wintrace.service.scheduler import Scheduler


def main() -> None:
    attempts = 0

    recovered = threading.Event()

    def unstable_task() -> int:
        nonlocal attempts

        attempts += 1

        print(f"Task attempt: {attempts}")

        if attempts <= 3:
            raise RuntimeError("Intentional recovery experiment failure")

        recovered.set()

        return 1

    scheduler = Scheduler(
        retry_base=0.5,
        retry_max=2.0,
    )

    scheduler.register(
        "recovery-test",
        unstable_task,
        interval=1.0,
    )

    print("===== FAILURE RECOVERY EXPERIMENT =====")

    started = time.monotonic()

    scheduler.start()

    try:
        if not recovered.wait(15):
            raise RuntimeError("Worker failed to recover")

    finally:
        unfinished = scheduler.stop(timeout=5)

    if unfinished:
        raise RuntimeError(f"Workers did not stop: {unfinished}")

    health = scheduler.health()[0]

    print(health.model_dump_json(indent=2))

    print(f"Recovery experiment duration: {time.monotonic() - started:.2f}s")

    assert health.failed_runs == 3

    assert health.successful_runs >= 1

    assert health.consecutive_failures == 0

    assert health.last_error is None

    assert health.state == "stopped"

    print("\n===== FAILURE RECOVERY PASSED =====")


if __name__ == "__main__":
    main()
