# Statistical Analysis and Anomaly Detection

WinTrace profiles Windows resource consumption using
descriptive statistics and baseline-dependent anomaly detection.

## Supported metrics

- CPU utilization
- Memory utilization
- Available physical memory
- Combined disk throughput
- Combined network throughput
- Process count

Unavailable metrics are excluded from their corresponding
series rather than replaced with artificial zero values.

## Statistical processing

The analytics package implements:

- Arithmetic mean
- Median
- Population variance
- Population standard deviation
- Median absolute deviation
- Interquartile range
- Interpolated percentiles
- Rolling mean and standard deviation

## Baseline profiling

A baseline requires at least 20 unique valid samples
by default.

Baseline samples are separated chronologically from
observation samples.

Overlapping observations are excluded to prevent
baseline leakage.

Duplicate timestamps and non-finite metric values
are removed.

## Anomaly detection

Three complementary methods are implemented:

| Method | Default threshold |
|--------|-------------------|
| Standard Z-score | 3.0 |
| Modified Z-score | 3.5 |
| IQR | 1.5 times IQR |

By default, at least two methods must identify
an unusual observation.

A minimum relative change of 10 percent is applied
when the baseline median is nonzero.

Zero-dispersion baselines disable the affected
Z-score methods rather than producing infinite scores.

The IQR method can remain available for constant baselines.

Method agreement is not a calibrated probability
or statistical confidence score.

## Trend analysis

Ordinary least squares regression estimates resource
consumption changes against elapsed time.

Trend classification considers both regression fit
and relative estimated change.

The result is classified as increasing, decreasing,
stable or insufficient data.

## Live analysis

    python -m scripts.run_analytics --baseline 30 --observations 20 --interval 1

## Controlled CPU experiment

    python -m scripts.experiment_analytics --workers 2

The experiment collects baseline, workload and recovery
telemetry using a bounded CPU workload.

## Synthetic validation

    python -m scripts.test_analytics_scenarios

## Benchmarking

    python -m scripts.benchmark_analytics --samples 1000 --iterations 50

    python -m scripts.benchmark_analytics --samples 10000 --iterations 20

Benchmark measurements exclude live telemetry collection.

## Limitations

Statistical anomalies are not necessarily performance problems.

A short baseline cannot represent all normal device workloads.

The baseline remains fixed during an individual analysis.

The engine does not model daily seasonality or workload classes.

Detection methods are related and are not independent evidence.

Rolling windows are sample-based rather than time-weighted.

A zero baseline median disables the relative-change guard.

The default agreement rule can miss anomalies in constant
or nearly constant metric series.

Synthetic validation does not establish real-world accuracy,
precision or recall.

The live analysis uses freshly collected telemetry.
Historical database-backed analytics will be integrated
through the API layer.

No Windows settings are modified.
