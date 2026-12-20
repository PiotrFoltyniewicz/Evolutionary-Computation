#pragma once

#include <ostream>
#include <string>

namespace lab9
{
    void runExperimentForFile(const std::string &filename, int instanceIndex,
                              std::ostream &results, std::ostream &summary, bool rtsOnly);
}
