import argparse
import statistics
import time

from wintrace.collectors.power import PowerCollector


def main() -> None:
    parser = argparse.ArgumentParser(description="Sample Windows battery telemetry.")

    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--interval", type=float, default=3.0)

    args = parser.parse_args()

    if not 1 <= args.samples <= 100:
        parser.error("--samples must be between 1 and 100")

    if not 1 <= args.interval <= 60:
        parser.error("--interval must be between 1 and 60")

    collector = PowerCollector()

    discharge_rates: list[float] = []
    collection_times: list[float] = []

    print("===== WINTRACE BATTERY EXPERIMENT =====")

    for index in range(args.samples):
        snapshot = collector.collect()

        battery = snapshot.battery

        collection_times.append(snapshot.collection_duration_ms)

        rate = battery.discharge_rate_mw

        if rate is not None and battery.discharging is True and rate > 0:
            discharge_rates.append(rate / 1000)

        print(
            f"Sample {index + 1} | "
            f"Charge={battery.charge_percent}% | "
            f"AC={battery.plugged_in} | "
            f"Discharge={rate} mW | "
            f"Latency={snapshot.collection_duration_ms:.2f} ms"
        )

        if index + 1 < args.samples:
            time.sleep(args.interval)

    print("\n===== EXPERIMENT RESULTS =====")

    print(f"Samples collected: {len(collection_times)}")
    print(f"Valid discharge samples: {len(discharge_rates)}")

    if discharge_rates:
        print(f"Average battery discharge: {statistics.mean(discharge_rates):.2f} W")

        print(f"Peak battery discharge: {max(discharge_rates):.2f} W")

    else:
        print("Battery discharge rate unavailable or not discharging.")

    print(f"Average collection latency: {statistics.mean(collection_times):.2f} ms")

    print("===== BATTERY EXPERIMENT FINISHED =====")


if __name__ == "__main__":
    main()
