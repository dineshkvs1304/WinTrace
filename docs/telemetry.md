# System Telemetry

WinTrace collects local Windows performance metrics through
a Python collector and a separate native C++ collector.

## Python collector

The Python collector provides:

- Overall and per-core CPU utilization
- CPU frequency and processor counts
- Physical memory and swap utilization
- Disk partition capacity
- Disk read and write throughput
- Disk operations per second
- Network throughput and packet rates
- System uptime and process counts

## Sampling

Each snapshot includes a UTC timestamp and the time required
to collect the metrics.

Disk and network rates are calculated from the difference
between consecutive cumulative counters.

Rate = (current counter - previous counter) / elapsed time

Elapsed time is measured using a monotonic clock.

The first sample establishes a baseline and does not report
disk or network throughput.

## Failure handling

Unavailable counters are represented as null rather than zero.

If a cumulative counter decreases, the corresponding rate
sample is discarded and a new baseline is established.

Inaccessible disk partitions are skipped with a warning.

## Units

- Storage and memory: bytes
- Throughput: bytes per second
- CPU and memory utilization: percentage
- CPU frequency: MHz
- Collection duration: milliseconds
- Uptime: seconds

## Usage

Run three samples at two-second intervals:

    python -m scripts.sample_telemetry --samples 3 --interval 2

Generate JSON Lines output:

    python -m scripts.sample_telemetry --samples 10 --interval 1 --json

## Limitations

Disk and network throughput are system-wide aggregates.

CPU utilization depends on the sampling interval.

CPU frequency information depends on hardware and operating
system support.

Network error and dropped-packet fields are cumulative counters.

The collector is stateful and should be used by a single
sampling worker rather than shared across concurrent requests.

The native collector and Python collector sample CPU usage
over different intervals, so their readings may differ.
