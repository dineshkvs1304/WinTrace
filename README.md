# WinTrace

[![WinTrace CI](https://github.com/dineshkvs1304/WinTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/dineshkvs1304/WinTrace/actions/workflows/ci.yml)

A Windows performance monitoring and diagnostics tool built with Python, C++, Win32 APIs, ETW, FastAPI and SQLite.

WinTrace collects system telemetry, identifies resource pressure, analyzes Windows reliability events and provides evidence-based optimization recommendations through an interactive dashboard.

![WinTrace Dashboard](docs/screenshots/overview.png)

## Features

- Live CPU, memory, disk and network monitoring.
- Native C++ telemetry collector using Win32 APIs.
- Process-level resource monitoring and ranking.
- Hardware inventory, battery health and power monitoring.
- Windows Event Log and reliability analysis.
- ETW performance trace recording and analysis.
- Statistical anomaly detection and trend estimation.
- Evidence-based diagnostics and recommendations.
- Background workers with exponential backoff.
- SQLite persistence with WAL and batch insertion.
- FastAPI REST endpoints and interactive dashboard.

## Architecture

```mermaid
flowchart TD
    A["Windows Operating System"] --> B["Native C++ Collector"]
    A --> C["Python System and Process Collectors"]
    A --> D["CIM, Power and Event Log Collectors"]
    A --> E["WPR and ETW Tracing"]
    C --> F["Background Collection Service"]
    D --> F
    F --> G["SQLite Telemetry Store"]
    E --> H["Trace Analysis"]
    H --> G
    G --> I["Diagnostic Engine"]
    G --> J["Statistical Analysis"]
    G --> K["Recommendation Engine"]
    L["Benchmarking Framework"] --> M["Benchmark Reports"]
    G --> N["FastAPI REST API"]
    I --> N
    J --> N
    K --> N
    M --> N
    N --> O["Interactive Dashboard"]
```

The native collector is independently executable. Continuous monitoring primarily uses the Python collectors.

## Technology Stack

| Layer | Technologies |
|---|---|
| Native telemetry | C++17, Win32 API, PSAPI |
| System monitoring | Python, psutil, pywin32 |
| Hardware and power | CIM, WMI, powercfg |
| Performance tracing | ETW, WPR, tracerpt |
| Backend | FastAPI, Pydantic, Uvicorn |
| Database | SQLite, WAL mode |
| Analytics | Descriptive statistics, anomaly detection |
| Frontend | HTML, CSS, JavaScript, Canvas |
| Testing | Pytest, pytest-cov |
| Code quality | Ruff, Mypy |
| CI | GitHub Actions |

## Getting Started

### Prerequisites

- Windows 10 or Windows 11.
- Python 3.12.
- Git.
- MSYS2 UCRT64 GCC for the optional native build.
- Administrator privileges for supported ETW recording operations.

### Installation

```powershell
git clone https://github.com/dineshkvs1304/WinTrace.git
cd WinTrace
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
```

### Run WinTrace

```powershell
python -m uvicorn wintrace.api.app:app --host 127.0.0.1 --port 8080
```

- Dashboard: http://127.0.0.1:8080/dashboard
- API documentation: http://127.0.0.1:8080/docs
- API health: http://127.0.0.1:8080/api/health

Background collection starts automatically. Allow several minutes for historical and statistical analysis.

### Native Collector

Adjust the compiler path in the build script if MSYS2 is installed in a different location.

```powershell
.\scripts\build_native.ps1
.\native\bin\wintrace-native.exe
```

## Performance Engineering

### Database Write Optimization

Comparison of individual SQLite transactions against batch insertion using equivalent record counts.

| Records | Iterations | Individual median (ms) | Batch median (ms) | Latency reduction | Speedup |
|---:|---:|---:|---:|---:|---:|
| 500 | 10 | 5705.476 | 33.914 | 99.41% | 168.23x |
| 1000 | 10 | 14936.747 | 52.562 | 99.65% | 284.17x |

Reproduce the database experiments:

```powershell
python -m scripts.benchmark_optimization --records 500 --iterations 10
python -m scripts.benchmark_optimization --records 1000 --iterations 10
```

### Component Performance

| Component | Iterations | Median latency (ms) | P95 latency (ms) |
|---|---:|---:|---:|
| system_collector | 20 | 13.725 | 19.257 |
| process_collector | 20 | 5010.506 | 5310.044 |
| native_collector | 20 | 272.811 | 278.965 |
| statistical_engine_1000 | 20 | 69.987 | 79.687 |

```powershell
python -m scripts.benchmark_components --iterations 20
```

Measurements were collected on a local Windows development machine. Results depend on hardware, workload and operating-system activity.

Database benchmarks measure insertion performance, not overall Windows performance. Comparisons do not establish statistical significance.

## Diagnostics and Statistical Analysis

- Sustained CPU and memory pressure detection.
- Storage capacity and disk activity analysis.
- Battery condition and reliability monitoring.
- Descriptive statistics and percentiles.
- Rolling statistics and baseline comparison.
- Z-score and modified Z-score anomaly detection.
- Interquartile-range anomaly detection.
- Linear trend estimation.

Recommendations include supporting evidence and do not automatically modify system settings.

## Dashboard

### Process Monitoring

![Process Monitor](docs/screenshots/processes.png)

### Diagnostics

![Diagnostics](docs/screenshots/diagnostics.png)

### Performance Benchmarks

![Benchmarks](docs/screenshots/benchmarks.png)

### Collector Health

![Collector Health](docs/screenshots/collector-health.png)

## REST API

| Endpoint | Purpose |
|---|---|
| GET /api/health | Database and collector health |
| GET /api/system/latest | Latest system telemetry |
| GET /api/system/history | Historical measurements |
| GET /api/system/summary | Aggregated resource usage |
| GET /api/processes | Ranked process metrics |
| GET /api/hardware | Hardware inventory |
| GET /api/power | Battery and power information |
| GET /api/power/history | Historical power telemetry |
| GET /api/events | Windows events |
| GET /api/reliability | Reliability analysis |
| GET /api/traces | ETW trace analysis |
| GET /api/benchmarks | Benchmark reports |
| GET /api/diagnostics | Diagnostic findings |
| GET /api/analytics | Statistical analysis |
| GET /api/recommendations | Optimization recommendations |

## Testing and Code Quality

Latest local verification:

- Tests reported: **633**
- Passed: **633**
- Failures: **0**
- Errors: **0**
- Skipped: **0**
- Line coverage: **94.11%**

```powershell
python -m ruff check .
python -m ruff format --check .
python -m mypy wintrace scripts
python -m pytest --cov=wintrace --cov-report=term-missing
python -m pip check
```

GitHub Actions is configured to build the native collector and execute automated verification on Windows.

## Repository Structure

```text
WinTrace/
    wintrace/
        collectors/
        diagnostics/
        analytics/
        benchmarking/
        tracing/
        storage/
        service/
        reports/
        api/
    native/
        include/
        src/
    dashboard/
        templates/
        static/
    scripts/
    tests/
    docs/
    .github/workflows/
```

## Engineering Decisions

- Native Windows APIs provide direct access to selected system metrics.
- SQLite avoids maintaining a separate database server.
- WAL mode supports concurrent readers and background writes.
- Batch insertion reduces transaction overhead.
- Independent workers isolate collector failures.
- Exponential backoff limits repeated immediate retries.
- Native browser APIs eliminate frontend build dependencies.
- Freshness checks distinguish stale telemetry from connectivity.

## Limitations

- WinTrace is a local diagnostics application, not a kernel debugger.
- ETW analysis summarizes events rather than providing full call-stack attribution.
- Hardware and battery measurements depend on device support.
- Diagnostic correlations do not establish causality.
- Statistical anomalies are heuristic observations.
- Historical queries have bounded result sizes.
- Automatic retention is disabled during dashboard operation.
- The application is intended for loopback access and has no authentication.
- Raw telemetry, databases, trace recordings and logs are excluded from version control.

## Author

**Dinesh KVS**

Computer Science and Engineering

GitHub: https://github.com/dineshkvs1304
