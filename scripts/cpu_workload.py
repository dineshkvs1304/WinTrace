import argparse
import math
import os
import time


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a bounded CPU workload for testing.")

    parser.add_argument(
        "--seconds",
        type=float,
        default=10.0,
    )

    args = parser.parse_args()

    if not 0 < args.seconds <= 30:
        parser.error("--seconds must be between 0 and 30")

    print(f"Workload PID: {os.getpid()}", flush=True)
    print(f"Duration: {args.seconds:.1f} seconds", flush=True)

    deadline = time.monotonic() + args.seconds

    iterations = 0
    checksum = 0.0

    while time.monotonic() < deadline:
        for number in range(1, 5000):
            checksum += math.sqrt(number)

        iterations += 4999

    print(f"Iterations: {iterations}")
    print(f"Checksum: {checksum:.2f}")
    print("Workload completed.")


if __name__ == "__main__":
    main()
