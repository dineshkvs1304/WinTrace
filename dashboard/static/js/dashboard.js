"use strict";

const $ = id => document.getElementById(id);

const titles = {
    overview: "System Overview",
    processes: "Process Monitor",
    hardware: "Hardware & Power",
    diagnostics: "Performance Diagnostics",
    analytics: "Statistical Analysis",
    reliability: "Windows Reliability",
    recommendations: "Optimization Recommendations",
    benchmarks: "Performance Benchmarks",
    traces: "ETW Performance Traces",
    service: "Collector Health"
};

let activePage = "overview";
let refreshRunning = false;
let refreshPending = false;
let historyData = [];

function escapeHtml(value) {
    return String(value ?? "Unavailable").replace(
        /[&<>"']/g,
        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]
    );
}

function number(value, digits = 1) {
    if (value === null || value === undefined) return "--";
    const result = Number(value);
    return Number.isFinite(result) ? result.toFixed(digits) : "--";
}

function bytes(value) {
    if (value === null || value === undefined) return "--";

    let size = Number(value);

    if (!Number.isFinite(size)) return "--";

    const units = ["B", "KiB", "MiB", "GiB", "TiB"];
    let index = 0;

    while (Math.abs(size) >= 1024 && index < units.length - 1) {
        size /= 1024;
        index++;
    }

    return `${size.toFixed(index === 0 ? 0 : 2)} ${units[index]}`;
}

function rate(value) {
    return value == null ? "--" : `${bytes(value)}/s`;
}

function timestamp(value) {
    if (!value) return "--";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
        ? "--"
        : date.toLocaleString();
}

function duration(seconds) {
    if (seconds == null) return "--";

    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);

    return `${hours}h ${minutes}m`;
}

function empty(message) {
    return `<div class="empty">${escapeHtml(message)}</div>`;
}

function infoRow(label, value) {
    return `
        <div class="info-row">
            <span>${escapeHtml(label)}</span>
            <strong>${escapeHtml(value)}</strong>
        </div>
    `;
}

function details(data) {
    return `
        <details>
            <summary>View detailed data</summary>
            <pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre>
        </details>
    `;
}

function warnings(items = []) {
    return items.map(item => empty(item)).join("");
}

function safeClass(value) {
    const allowed = ["high", "medium", "low", "critical", "warning"];

    return allowed.includes(value) ? value : "";
}

function setBar(id, value) {
    const width = Math.max(0, Math.min(100, Number(value) || 0));
    $(id).style.width = `${width}%`;
}

function table(headers, rows) {
    if (!rows.length) return empty("No records available.");

    return `
        <table>
            <thead>
                <tr>
                    ${headers.map(item => `<th>${escapeHtml(item)}</th>`).join("")}
                </tr>
            </thead>
            <tbody>
                ${rows.map(row => `
                    <tr>
                        ${row.map(item => `<td>${escapeHtml(item)}</td>`).join("")}
                    </tr>
                `).join("")}
            </tbody>
        </table>
    `;
}

async function api(path) {
    const response = await fetch(path, {
        cache: "no-store",
        signal: AbortSignal.timeout(30000)
    });

    if (!response.ok) {
        let message = `HTTP ${response.status}`;

        try {
            const body = await response.json();

            if (typeof body.detail === "string") {
                message = body.detail;
            }
        } catch {
            // Keep the HTTP status when no JSON error is available.
        }

        throw new Error(message);
    }

    return response.json();
}

async function optionalApi(path) {
    try {
        return await api(path);
    } catch {
        return null;
    }
}

function processTable(processes) {
    return table(
        ["Process", "PID", "CPU %", "Memory", "Read/s",
         "Write/s", "Threads", "Handles"],
        processes.map(process => [
            process.name,
            process.pid,
            number(process.cpu_percent),
            bytes(process.memory_bytes),
            rate(process.read_bytes_per_second),
            rate(process.write_bytes_per_second),
            process.thread_count,
            process.handle_count
        ])
    );
}

function drawChart(data) {
    const canvas = $("performance-chart");

    if (!canvas.clientWidth) return;

    const context = canvas.getContext("2d");

    if (!context) return;

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;

    canvas.width = width * ratio;
    canvas.height = height * ratio;

    context.scale(ratio, ratio);
    context.clearRect(0, 0, width, height);

    const left = 45;
    const right = 15;
    const top = 15;
    const bottom = 30;

    const chartWidth = width - left - right;
    const chartHeight = height - top - bottom;

    if (chartWidth <= 0 || chartHeight <= 0) return;

    context.font = "11px Segoe UI";
    context.fillStyle = "#94a3b8";
    context.strokeStyle = "#283449";
    context.lineWidth = 1;

    for (let value = 0; value <= 100; value += 25) {
        const y = top + chartHeight * (1 - value / 100);

        context.fillText(`${value}%`, 5, y + 4);

        context.beginPath();
        context.moveTo(left, y);
        context.lineTo(width - right, y);
        context.stroke();
    }

    if (data.length < 2) {
        context.fillText(
            "Collecting performance history...",
            left + 10,
            height / 2
        );
        return;
    }

    const points = data
        .map(item => ({
            ...item,
            time: new Date(item.timestamp).getTime()
        }))
        .filter(item => Number.isFinite(item.time))
        .sort((a, b) => a.time - b.time);

    if (points.length < 2) return;

    const start = points[0].time;
    const end = points[points.length - 1].time;
    const span = Math.max(1, end - start);

    function drawLine(key, color) {
        context.beginPath();
        context.strokeStyle = color;
        context.lineWidth = 2;

        let previous = null;

        points.forEach(point => {
            if (point[key] == null || !Number.isFinite(Number(point[key]))) {
                previous = null;
                return;
            }

            const x = left + chartWidth * (point.time - start) / span;
            const value = Math.max(0, Math.min(100, Number(point[key])));
            const y = top + chartHeight * (1 - value / 100);

            if (previous === null || point.time - previous > 15000) {
                context.moveTo(x, y);
            } else {
                context.lineTo(x, y);
            }

            previous = point.time;
        });

        context.stroke();
    }

    drawLine("cpu_percent", "#38bdf8");
    drawLine("memory_percent", "#a78bfa");

    context.fillStyle = "#94a3b8";

    context.fillText(
        new Date(start).toLocaleTimeString(),
        left,
        height - 7
    );

    const lastLabel = new Date(end).toLocaleTimeString();

    context.fillText(
        lastLabel,
        width - right - context.measureText(lastLabel).width,
        height - 7
    );
}

async function loadOverview() {
    const hours = $("history-hours").value;

    const [system, power, history, processes] = await Promise.all([
        api("/api/system/latest"),
        optionalApi("/api/power"),
        api(`/api/system/history?hours=${hours}&limit=10000`),
        optionalApi("/api/processes?metric=cpu&limit=5")
    ]);

    const cpu = system.cpu;
    const memory = system.memory;

    $("cpu-value").textContent = `${number(cpu.utilization_percent)}%`;

    $("cpu-detail").textContent =
        `${cpu.physical_cores ?? "--"} cores / ${cpu.logical_cores ?? "--"} threads`;

    setBar("cpu-bar", cpu.utilization_percent);

    $("memory-value").textContent =
        `${number(memory.utilization_percent)}%`;

    $("memory-detail").textContent =
        `${bytes(memory.used_bytes)} / ${bytes(memory.total_bytes)}`;

    setBar("memory-bar", memory.utilization_percent);

    $("process-count").textContent = system.system.process_count;

    $("uptime-value").textContent =
        `Uptime: ${duration(system.system.uptime_seconds)}`;

    const battery = power?.battery;

    $("battery-value").textContent =
        battery?.available && battery.charge_percent != null
            ? `${number(battery.charge_percent, 0)}%`
            : "--";

    $("battery-detail").textContent =
        !battery?.available ? "Battery unavailable" :
        battery.plugged_in === true ? "AC power connected" :
        battery.plugged_in === false ? "Running on battery" :
        "Power source unavailable";

    setBar("battery-bar", battery?.charge_percent);

    $("storage-list").innerHTML = system.disks.length
        ? system.disks.map(disk => `
            <div>
                ${infoRow(disk.mountpoint, `${number(disk.utilization_percent)}%`)}
                <div class="progress">
                    <div style="width:${Math.max(
                        0, Math.min(100, Number(disk.utilization_percent) || 0)
                    )}%"></div>
                </div>
                <p>${escapeHtml(bytes(disk.free_bytes))} free of
                   ${escapeHtml(bytes(disk.total_bytes))}</p>
            </div>
        `).join("")
        : empty("Storage information unavailable.");

    $("throughput-list").innerHTML = [
        infoRow("Disk read", rate(system.disk_io?.read_bytes_per_second)),
        infoRow("Disk write", rate(system.disk_io?.write_bytes_per_second)),
        infoRow("Network upload", rate(system.network?.sent_bytes_per_second)),
        infoRow("Network download", rate(system.network?.received_bytes_per_second)),
        infoRow("Available RAM", bytes(memory.available_bytes)),
        infoRow("Collection latency", `${number(system.collection_duration_ms)} ms`),
        infoRow("Telemetry timestamp", timestamp(system.timestamp))
    ].join("");

    $("overview-processes").innerHTML = processes
        ? processTable(processes.processes)
        : empty("Waiting for process telemetry.");

    historyData = history;
    drawChart(historyData);
}

async function loadProcesses() {
    const metric = $("process-metric").value;

    const result = await api(
        `/api/processes?metric=${encodeURIComponent(metric)}&limit=50`
    );

    $("process-table").innerHTML =
        infoRow("Collected processes", result.collected_processes) +
        infoRow("Snapshot time", timestamp(result.timestamp)) +
        processTable(result.processes) +
        warnings(result.warnings);
}

async function loadHardware() {
    const [hardware, power] = await Promise.all([
        optionalApi("/api/hardware"),
        optionalApi("/api/power")
    ]);

    $("device-info").innerHTML = hardware ? [
        infoRow("Manufacturer", hardware.device.manufacturer),
        infoRow("Model", hardware.device.model),
        infoRow("Architecture", hardware.device.architecture),
        infoRow("Operating system", hardware.device.operating_system),
        infoRow("OS version", hardware.device.os_version),
        infoRow("OS build", hardware.device.os_build),
        infoRow("Installed RAM", bytes(hardware.device.total_memory_bytes)),
        infoRow("BIOS version", hardware.bios?.version)
    ].join("") : empty("Hardware collection is not available yet.");

    $("power-info").innerHTML = power ? [
        infoRow("Battery available", power.battery.available ? "Yes" : "No"),
        infoRow("Charge", `${number(power.battery.charge_percent)}%`),
        infoRow("AC connected", power.battery.plugged_in),
        infoRow("Remaining runtime", duration(power.battery.remaining_seconds)),
        infoRow("Power plan", power.active_power_plan?.name),
        infoRow("Voltage", power.battery.voltage_mv == null
            ? "--" : `${power.battery.voltage_mv} mV`),
        infoRow("Discharge rate", power.battery.discharge_rate_mw == null
            ? "--" : `${number(power.battery.discharge_rate_mw / 1000)} W`),
        warnings(power.warnings)
    ].join("") : empty("Power information unavailable.");

    if (!hardware) {
        $("hardware-components").innerHTML = empty("Waiting for hardware data.");
        return;
    }

    $("hardware-components").innerHTML = `
        <h4>Processors</h4>
        ${table(
            ["Processor", "Cores", "Logical processors", "Max MHz"],
            hardware.processors.map(item => [
                item.name, item.physical_cores,
                item.logical_processors, item.max_clock_mhz
            ])
        )}
        <h4>Graphics Devices</h4>
        ${table(
            ["Device", "Driver", "Status"],
            hardware.graphics_devices.map(item => [
                item.name, item.driver_version, item.status
            ])
        )}
        <h4>Memory Modules</h4>
        ${table(
            ["Manufacturer", "Capacity", "Speed MHz"],
            hardware.memory_modules.map(item => [
                item.manufacturer, bytes(item.capacity_bytes), item.speed_mhz
            ])
        )}
        <h4>Storage Devices</h4>
        ${table(
            ["Model", "Capacity", "Interface", "Status"],
            hardware.storage_devices.map(item => [
                item.model, bytes(item.capacity_bytes),
                item.interface_type, item.status
            ])
        )}
        <h4>Battery Health</h4>
        ${table(
            ["Design mWh", "Full charge mWh", "Health %", "Cycles"],
            hardware.battery_health.map(item => [
                item.design_capacity_mwh,
                item.full_charge_capacity_mwh,
                number(item.health_percent),
                item.cycle_count
            ])
        )}
        ${warnings(hardware.warnings)}
    `;
}

async function loadDiagnostics() {
    const report = await api("/api/diagnostics?minutes=5");

    $("diagnostic-results").innerHTML =
        infoRow("Overall severity", report.overall_severity) +
        infoRow("System samples", report.system_samples) +
        infoRow("Sufficient system data", report.sufficient_system_data) +
        warnings(report.warnings) +
        (
            report.findings.length
                ? report.findings.map(finding => `
                    <div class="result-card ${safeClass(finding.severity)}">
                        <span class="tag">${escapeHtml(finding.severity)}</span>
                        <h4>${escapeHtml(finding.title)}</h4>
                        <p>${escapeHtml(finding.description)}</p>
                        ${finding.evidence.map(item => infoRow(
                            item.metric,
                            `${number(item.observed_value)} ${item.unit}`
                        )).join("")}
                        ${details(finding)}
                    </div>
                `).join("")
                : empty("No findings triggered by the available telemetry.")
        );
}

function renderAnalytics(data) {
    const entries = Object.entries(data);

    const simple = entries.filter(([, value]) =>
        value === null || typeof value !== "object"
    );

    const nested = entries.filter(([, value]) =>
        value !== null && typeof value === "object"
    );

    return simple.map(([key, value]) =>
        infoRow(key.replaceAll("_", " "), value)
    ).join("") + nested.map(([key, value]) => `
        <div class="result-card">
            <h4>${escapeHtml(key.replaceAll("_", " "))}</h4>
            ${Array.isArray(value)
                ? infoRow("Records", value.length)
                : Object.entries(value)
                    .filter(([, item]) => item === null || typeof item !== "object")
                    .map(([name, item]) =>
                        infoRow(name.replaceAll("_", " "), item)
                    ).join("")
            }
            ${details(value)}
        </div>
    `).join("");
}

async function loadAnalytics() {
    const report = await api("/api/analytics?minutes=2");

    $("analytics-results").innerHTML = renderAnalytics(report);
}

async function loadReliability() {
    const [report, events] = await Promise.all([
        api("/api/reliability?hours=24"),
        api("/api/events?hours=24&limit=100")
    ]);

    $("reliability-summary").innerHTML = [
        infoRow("Total stored events", report.total_events),
        infoRow("Critical events", report.critical_count),
        infoRow("Errors", report.error_count),
        infoRow("Warnings", report.warning_count),
        infoRow("Correlated incidents", report.incidents.length),
        warnings(report.warnings),
        details(report)
    ].join("");

    $("event-table").innerHTML = table(
        ["Timestamp", "Severity", "Provider", "Event ID", "Category"],
        events.map(event => [
            timestamp(event.timestamp),
            event.severity,
            event.provider,
            event.event_id,
            event.category
        ])
    );
}

async function loadRecommendations() {
    const report = await api("/api/recommendations");

    $("recommendation-results").innerHTML =
        warnings(report.warnings) +
        (
            report.recommendations.length
                ? report.recommendations.map(item => `
                    <div class="result-card ${safeClass(item.priority)}">
                        <span class="tag">${escapeHtml(item.priority)} priority</span>
                        <h4>${escapeHtml(item.title)}</h4>
                        <ul>
                            ${item.evidence.map(value =>
                                `<li>${escapeHtml(value)}</li>`
                            ).join("")}
                        </ul>
                        <p><strong>Recommended action:</strong>
                           ${escapeHtml(item.action)}</p>
                        <p><strong>Potential benefit:</strong>
                           ${escapeHtml(item.expected_benefit)}</p>
                    </div>
                `).join("")
                : empty("No recommendations triggered by current telemetry.")
        );
}

async function loadBenchmarks() {
    const report = await api("/api/benchmarks?limit=5");

    const components = report.components[0]?.report?.results ?? [];

    $("benchmark-table").innerHTML = table(
        ["Component", "Iterations", "Median ms", "P95 ms", "Ops/sec"],
        components.map(item => [
            item.name,
            item.config.iterations,
            number(item.median_ms, 3),
            number(item.p95_ms, 3),
            number(item.operations_per_second, 2)
        ])
    );

    $("optimization-results").innerHTML =
        report.database_optimization.length
            ? report.database_optimization.map(file => {
                const comparison = file.report.comparisons?.[0];
                const baseline = file.report.results?.[0];

                if (!comparison) return "";

                return `
                    <div class="result-card">
                        <h4>${escapeHtml(
                            baseline?.config?.operations_per_iteration
                        )} records per iteration</h4>
                        ${infoRow(
                            "Individual inserts",
                            `${number(comparison.baseline_median_ms, 3)} ms`
                        )}
                        ${infoRow(
                            "Batch inserts",
                            `${number(comparison.candidate_median_ms, 3)} ms`
                        )}
                        ${infoRow(
                            "Latency reduction",
                            `${number(comparison.improvement_percent, 2)}%`
                        )}
                        ${infoRow(
                            "Speedup",
                            `${number(comparison.speedup, 2)}x`
                        )}
                        ${infoRow("Result", comparison.status)}
                        ${infoRow("Report", file.filename)}
                    </div>
                `;
            }).join("")
            : empty("No database benchmark reports found.");
}

async function loadTraces() {
    const result = await api("/api/traces");

    $("trace-table").innerHTML = table(
        ["Trace", "Events", "Event types", "Size", "Timestamp"],
        result.analyses.map(item => [
            item.source_file,
            item.total_events,
            item.unique_event_types,
            bytes(item.source_size_bytes),
            timestamp(item.timestamp)
        ])
    );

    $("experiment-table").innerHTML = table(
        ["Workers", "Baseline CPU %", "Workload CPU %", "Recovery CPU %"],
        result.experiments.map(item => [
            item.worker_count,
            number(item.baseline_cpu_percent),
            number(item.workload_cpu_percent),
            number(item.recovery_cpu_percent)
        ])
    );
}

async function loadService() {
    const result = await api("/api/health");

    const service = result.service;
    const database = result.database;

    $("service-summary").innerHTML = service ? [
        infoRow("Service state", service.state),
        infoRow("Active workers", service.active_workers),
        infoRow("Healthy workers", service.healthy_workers),
        infoRow("Degraded workers", service.degraded_workers),
        infoRow("Records written", service.total_records_written),
        infoRow("Service uptime", duration(service.uptime_seconds))
    ].join("") : empty("Background collection is disabled.");

    $("worker-table").innerHTML = service ? table(
        ["Worker", "State", "Successful runs", "Failures", "Records", "Last error"],
        service.workers.map(worker => [
            worker.name,
            worker.state,
            worker.successful_runs,
            worker.failed_runs,
            worker.records_written,
            worker.last_error ?? "None"
        ])
    ) : "";

    $("database-info").innerHTML = [
        infoRow("Schema version", database.schema_version),
        infoRow("Database size", bytes(database.database_size_bytes)),
        infoRow("WAL size", bytes(database.wal_size_bytes)),
        infoRow("Journal mode", database.journal_mode),
        infoRow("Total records", database.total_records),
        ...Object.entries(database.table_counts).map(([key, value]) =>
            infoRow(key.replaceAll("_", " "), value)
        )
    ].join("");
}

const loaders = {
    overview: loadOverview,
    processes: loadProcesses,
    hardware: loadHardware,
    diagnostics: loadDiagnostics,
    analytics: loadAnalytics,
    reliability: loadReliability,
    recommendations: loadRecommendations,
    benchmarks: loadBenchmarks,
    traces: loadTraces,
    service: loadService
};

async function refresh() {
    if (refreshRunning) {
        refreshPending = true;
        return;
    }

    refreshRunning = true;

    const page = activePage;

    $("refresh-button").disabled = true;

    try {
        const health = await api("/api/health");

        if (health.telemetry_fresh === false) {
            $("connection-status").textContent =
                "Connected - telemetry unavailable or stale";

            $("connection-status").className = "status degraded";

        } else if (health.service?.degraded_workers > 0) {
            $("connection-status").textContent =
                "Connected - collector warnings";

            $("connection-status").className = "status degraded";

        } else {
            $("connection-status").textContent = "Connected";
            $("connection-status").className = "status online";
        }

        try {
            await loaders[page]();

            if (activePage === page) {
                $("error-banner").classList.add("hidden");

                $("last-updated").textContent =
                    `Last refreshed: ${new Date().toLocaleTimeString()}`;
            }
        } catch (error) {
            if (activePage === page) {
                $("error-banner").textContent = error.message;
                $("error-banner").classList.remove("hidden");
            }
        }

    } catch {
        $("connection-status").textContent = "Disconnected";
        $("connection-status").className = "status offline";

        $("error-banner").textContent =
            "Unable to connect to WinTrace. Verify that the API server is running.";

        $("error-banner").classList.remove("hidden");

    } finally {
        refreshRunning = false;
        $("refresh-button").disabled = false;

        if (refreshPending) {
            refreshPending = false;
            refresh();
        }
    }
}

function navigate(page) {
    if (!loaders[page]) return;

    activePage = page;

    document.querySelectorAll(".page").forEach(section => {
        section.classList.toggle("active", section.id === page);
    });

    document.querySelectorAll(".nav-item").forEach(button => {
        button.classList.toggle("active", button.dataset.page === page);
    });

    $("page-title").textContent = titles[page];

    $("error-banner").classList.add("hidden");

    refresh();
}

document.querySelectorAll(".nav-item").forEach(button => {
    button.addEventListener("click", () => navigate(button.dataset.page));
});

$("refresh-button").addEventListener("click", refresh);

$("history-hours").addEventListener("change", refresh);

$("process-metric").addEventListener("change", refresh);

window.addEventListener("resize", () => {
    if (activePage === "overview") drawChart(historyData);
});

setInterval(() => {
    const livePages = ["overview", "processes", "service"];

    if ($("auto-refresh").checked && livePages.includes(activePage)) {
        refresh();
    }
}, 5000);

refresh();
