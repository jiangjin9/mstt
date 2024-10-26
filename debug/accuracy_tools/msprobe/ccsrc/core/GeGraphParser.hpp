#pragma once

#include <string>
#include <vector>

namespace MindStudioDebugger {

class GeGraphParser {
public:
    GeGraphParser(const std::vector<std::string>& files);
    ~GeGraphParser() = default;

    std::vector<std::string> GetAllKernels() const;
};

}