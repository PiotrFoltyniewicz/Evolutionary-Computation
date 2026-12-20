#include "hea.hpp"
#include "lab2_methods.hpp"
#include "metaheuristics.hpp"
#include "move_list_search.hpp"

namespace lab9
{
    namespace
    {
        Solution randomSubpaths(const Solution &first, const Solution &second, std::mt19937 &generator)
        {
            std::array<int, PROBLEMSIZE> position;
            position.fill(-1);
            for (int i = 0; i < SOLUTIONSIZE; ++i)
                position[second[i]] = i;

            auto sharedEdge = [&](int i)
            {
                const int a = position[first[i]];
                const int b = position[first[(i + 1) % SOLUTIONSIZE]];
                const int gap = std::abs(a - b);
                return a >= 0 && b >= 0 && (gap == 1 || gap == SOLUTIONSIZE - 1);
            };

            // Cut at a non-shared edge so a path crossing index zero stays intact.
            int cut = 0;
            while (cut < SOLUTIONSIZE && sharedEdge(cut))
                ++cut;
            if (cut == SOLUTIONSIZE)
                return first;

            std::vector<Solution> paths;
            std::array<bool, PROBLEMSIZE> used{};
            int count = 0;
            for (int step = 1; step <= SOLUTIONSIZE; ++step)
            {
                const int i = (cut + step) % SOLUTIONSIZE;
                const int node = first[i];
                if (position[node] < 0)
                    continue;
                if (!sharedEdge((i + SOLUTIONSIZE - 1) % SOLUTIONSIZE))
                    paths.emplace_back();
                paths.back().push_back(node);
                used[node] = true;
                ++count;
            }

            Solution available;
            for (int node = 0; node < PROBLEMSIZE; ++node)
                if (!used[node])
                    available.push_back(node);
            std::shuffle(available.begin(), available.end(), generator);
            for (int i = 0; i < SOLUTIONSIZE - count; ++i)
                paths.push_back({available[i]});

            std::shuffle(paths.begin(), paths.end(), generator);
            Solution child;
            child.reserve(SOLUTIONSIZE);
            for (auto &path : paths)
            {
                if (path.size() > 1 && std::bernoulli_distribution(0.5)(generator))
                    std::reverse(path.begin(), path.end());
                child.insert(child.end(), path.begin(), path.end());
            }
            return child;
        }

        Solution commonNodes(const Solution &first, const Solution &second, bool cycleRepair,
                             std::mt19937 &generator)
        {
            std::array<bool, PROBLEMSIZE> present{};
            for (int node : second)
                present[node] = true;
            Solution child;
            for (int node : first)
                if (present[node])
                    child.push_back(node);
            // Weighted repair needs at least one node.
            if (child.empty())
                child.push_back(first[std::uniform_int_distribution<int>(0, SOLUTIONSIZE - 1)(generator)]);
            if (!cycleRepair)
            {
                const int origin = std::uniform_int_distribution<int>(0, child.size() - 1)(generator);
                std::rotate(child.begin(), child.begin() + origin, child.end());
            }
            return child;
        }

        struct Individual
        {
            Solution solution;
            int objective;
        };
    }

    SearchResult hybridEvolutionarySearch(const Nodes &nodes, Variant variant, bool cycleRepair,
                                          std::mt19937 &generator,
                                          std::chrono::duration<double, std::milli> budget)
    {
        using Clock = std::chrono::steady_clock;
        const auto start = Clock::now();
        const auto deadline = start + budget;
        SearchResult result;
        std::vector<Individual> population;
        population.reserve(POPULATION_SIZE);
        auto duplicate = [&](int value)
        {
            return std::any_of(population.begin(), population.end(),
                               [value](const Individual &item) { return item.objective == value; });
        };
        auto cheaper = [](const Individual &a, const Individual &b) { return a.objective < b.objective; };

        while (population.size() < POPULATION_SIZE)
        {
            if (Clock::now() >= deadline)
                throw std::runtime_error("Time budget exhausted before obtaining 20 distinct local optima");
            auto solution = lab6::randomStartingSolution(generator);
            const int value = moveListLocalSearch(nodes, solution);
            ++result.localSearchRuns;
            if (!duplicate(value))
                population.push_back({std::move(solution), value});
        }
        result.initialObjective = std::min_element(population.begin(), population.end(), cheaper)->objective;

        const bool useRTS = variant == Variant::HEA2RTS || variant == Variant::HEA2RTSNoLS;
        std::uniform_int_distribution<int> parent(0, POPULATION_SIZE - 1);
        while (Clock::now() < deadline)
        {
            const int a = parent(generator);
            int b = parent(generator);
            while (b == a)
                b = parent(generator);
            const auto &first = population[a].solution;
            const auto &second = population[b].solution;
            Solution child;
            int value = 0;
            if (variant == Variant::HEA1)
                child = randomSubpaths(first, second, generator);
            else
            {
                child = commonNodes(first, second, cycleRepair, generator);
                value = completeWeightedSumSolution(nodes, child, cycleRepair);
            }
            if (variant != Variant::HEA2NoLS && variant != Variant::HEA2RTSNoLS)
            {
                value = moveListLocalSearch(nodes, child);
                ++result.localSearchRuns;
            }
            ++result.iterations;
            if (duplicate(value))
                continue;
            auto competitor = population.begin();
            if (useRTS)
            {
                // Compare membership after any offspring LS. Ties favor the worse objective.
                std::array<bool, PROBLEMSIZE> selected{};
                for (int node : child)
                    selected[node] = true;
                int mostShared = -1;
                for (auto it = population.begin(); it != population.end(); ++it)
                {
                    int shared = 0;
                    for (int node : it->solution)
                        shared += selected[node];
                    if (shared > mostShared || (shared == mostShared && it->objective > competitor->objective))
                    {
                        mostShared = shared;
                        competitor = it;
                    }
                }
            }
            else
                competitor = std::max_element(population.begin(), population.end(), cheaper);

            if (value < competitor->objective)
            {
                *competitor = {std::move(child), value};
                ++result.replacements;
            }
        }
        auto best = std::min_element(population.begin(), population.end(), cheaper);
        result.solution = std::move(best->solution);
        result.objective = best->objective;
        result.elapsedMs = std::chrono::duration<double, std::milli>(Clock::now() - start).count();
        return result;
    }
}
