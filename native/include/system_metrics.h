#ifndef WINTRACE_SYSTEM_METRICS_H
#define WINTRACE_SYSTEM_METRICS_H

#include <cstdint>
#include <string>

namespace wintrace {

struct SystemMetrics {
    double cpu_percent = 0.0;

    std::uint64_t total_memory_bytes = 0;
    std::uint64_t available_memory_bytes = 0;
    std::uint64_t total_virtual_bytes = 0;
    std::uint64_t available_virtual_bytes = 0;

    unsigned int memory_load_percent = 0;

    std::uint64_t uptime_ms = 0;

    unsigned int logical_processors = 0;
    unsigned int page_size = 0;

    std::string architecture;

    unsigned int process_count = 0;
    unsigned int thread_count = 0;
    unsigned int handle_count = 0;

    int battery_percent = -1;
    int battery_life_seconds = -1;
    int ac_line_status = -1;
};

SystemMetrics collect_system_metrics();
std::string to_json(const SystemMetrics& metrics);

}

#endif
