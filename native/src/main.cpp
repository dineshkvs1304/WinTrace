#include "system_metrics.h"

#include <exception>
#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    if (argc > 1) {
        const std::string argument = argv[1];

        if (argument == "--version") {
            std::cout << "WinTrace native collector 0.1.0\n";
            return 0;
        }

        if (argument == "--help") {
            std::cout
                << "Usage: wintrace-native.exe [--version|--help]\n"
                << "Collects Windows system metrics as JSON.\n";

            return 0;
        }

        std::cerr << "Unknown argument: " << argument << "\n";
        return 2;
    }

    try {
        const auto metrics = wintrace::collect_system_metrics();

        std::cout << wintrace::to_json(metrics) << "\n";

        return 0;

    } catch (const std::exception& error) {
        std::cerr << "Collection failed: "
                  << error.what() << "\n";

        return 1;
    }
}
