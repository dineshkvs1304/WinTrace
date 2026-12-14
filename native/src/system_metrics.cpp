#include "system_metrics.h"

#include <windows.h>
#include <psapi.h>

#include <chrono>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <thread>

namespace wintrace {

namespace {

std::uint64_t filetime_value(const FILETIME& time) {
    ULARGE_INTEGER value;

    value.LowPart = time.dwLowDateTime;
    value.HighPart = time.dwHighDateTime;

    return value.QuadPart;
}

std::runtime_error windows_error(const std::string& operation) {
    return std::runtime_error(
        operation + " failed with Windows error " +
        std::to_string(GetLastError())
    );
}

double read_cpu_usage() {
    FILETIME idle_before, kernel_before, user_before;
    FILETIME idle_after, kernel_after, user_after;

    if (!GetSystemTimes(
            &idle_before,
            &kernel_before,
            &user_before)) {
        throw windows_error("GetSystemTimes");
    }

    std::this_thread::sleep_for(
        std::chrono::milliseconds(250)
    );

    if (!GetSystemTimes(
            &idle_after,
            &kernel_after,
            &user_after)) {
        throw windows_error("GetSystemTimes");
    }

    const auto idle =
        filetime_value(idle_after) -
        filetime_value(idle_before);

    const auto kernel =
        filetime_value(kernel_after) -
        filetime_value(kernel_before);

    const auto user =
        filetime_value(user_after) -
        filetime_value(user_before);

    // Windows kernel time already includes idle time.
    const auto total = kernel + user;

    if (total == 0 || idle > total) {
        return 0.0;
    }

    return 100.0 *
        static_cast<double>(total - idle) /
        static_cast<double>(total);
}

std::string architecture_name(WORD architecture) {
    switch (architecture) {
        case PROCESSOR_ARCHITECTURE_AMD64:
            return "x64";

        case PROCESSOR_ARCHITECTURE_INTEL:
            return "x86";

        case PROCESSOR_ARCHITECTURE_ARM64:
            return "ARM64";

        case PROCESSOR_ARCHITECTURE_ARM:
            return "ARM";

        default:
            return "Unknown";
    }
}

void read_memory(SystemMetrics& metrics) {
    MEMORYSTATUSEX memory{};
    memory.dwLength = sizeof(memory);

    if (!GlobalMemoryStatusEx(&memory)) {
        throw windows_error("GlobalMemoryStatusEx");
    }

    metrics.total_memory_bytes = memory.ullTotalPhys;
    metrics.available_memory_bytes = memory.ullAvailPhys;
    metrics.total_virtual_bytes = memory.ullTotalVirtual;
    metrics.available_virtual_bytes = memory.ullAvailVirtual;
    metrics.memory_load_percent = memory.dwMemoryLoad;
}

void read_hardware(SystemMetrics& metrics) {
    SYSTEM_INFO info{};

    GetNativeSystemInfo(&info);

    metrics.logical_processors =
        GetActiveProcessorCount(ALL_PROCESSOR_GROUPS);

    metrics.page_size = info.dwPageSize;

    metrics.architecture =
        architecture_name(info.wProcessorArchitecture);

    metrics.uptime_ms = GetTickCount64();
}

void read_performance(SystemMetrics& metrics) {
    PERFORMANCE_INFORMATION info{};
    info.cb = sizeof(info);

    if (!GetPerformanceInfo(&info, sizeof(info))) {
        throw windows_error("GetPerformanceInfo");
    }

    metrics.process_count = info.ProcessCount;
    metrics.thread_count = info.ThreadCount;
    metrics.handle_count = info.HandleCount;
}

void read_power(SystemMetrics& metrics) {
    SYSTEM_POWER_STATUS power{};

    if (!GetSystemPowerStatus(&power)) {
        return;
    }

    if (power.BatteryLifePercent <= 100 &&
        (power.BatteryFlag & 128) == 0) {
        metrics.battery_percent = power.BatteryLifePercent;
    }

    if (power.BatteryLifeTime != static_cast<DWORD>(-1) &&
        power.BatteryLifeTime <= 2147483647UL) {
        metrics.battery_life_seconds =
            static_cast<int>(power.BatteryLifeTime);
    }

    if (power.ACLineStatus <= 1) {
        metrics.ac_line_status = power.ACLineStatus;
    }
}

}

SystemMetrics collect_system_metrics() {
    SystemMetrics metrics;

    metrics.cpu_percent = read_cpu_usage();

    read_memory(metrics);
    read_hardware(metrics);
    read_performance(metrics);
    read_power(metrics);

    return metrics;
}

std::string to_json(const SystemMetrics& metrics) {
    std::ostringstream output;

    output << std::fixed << std::setprecision(2);

    output << "{"
           << "\"cpu_percent\":" << metrics.cpu_percent << ","
           << "\"total_memory_bytes\":"
           << metrics.total_memory_bytes << ","
           << "\"available_memory_bytes\":"
           << metrics.available_memory_bytes << ","
           << "\"total_virtual_bytes\":"
           << metrics.total_virtual_bytes << ","
           << "\"available_virtual_bytes\":"
           << metrics.available_virtual_bytes << ","
           << "\"memory_load_percent\":"
           << metrics.memory_load_percent << ","
           << "\"uptime_ms\":" << metrics.uptime_ms << ","
           << "\"logical_processors\":"
           << metrics.logical_processors << ","
           << "\"page_size\":" << metrics.page_size << ","
           << "\"architecture\":\""
           << metrics.architecture << "\","
           << "\"process_count\":" << metrics.process_count << ","
           << "\"thread_count\":" << metrics.thread_count << ","
           << "\"handle_count\":" << metrics.handle_count << ","
           << "\"battery_percent\":" << metrics.battery_percent << ","
           << "\"battery_life_seconds\":"
           << metrics.battery_life_seconds << ","
           << "\"ac_line_status\":" << metrics.ac_line_status
           << "}";

    return output.str();
}

}
