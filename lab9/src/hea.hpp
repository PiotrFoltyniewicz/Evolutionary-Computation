#pragma once

#include "types.hpp"
#include <chrono>
#include <random>

namespace lab9
{
    inline constexpr int RUNS = 20;
    inline constexpr unsigned BASE_SEED = 20261117;
    inline constexpr int POPULATION_SIZE = 20;
    enum class Variant { HEA1, HEA2, HEA2NoLS, HEA2RTS, HEA2RTSNoLS };

    struct SearchResult
    {
        Solution solution;
        int objective = 0;
        int initialObjective = 0;
        int iterations = 0;
        int localSearchRuns = 0;
        int replacements = 0;
        double elapsedMs = 0;
    };

    SearchResult hybridEvolutionarySearch(const Nodes &nodes, Variant variant, bool cycleRepair,
                                          std::mt19937 &generator,
                                          std::chrono::duration<double, std::milli> budget);
}
