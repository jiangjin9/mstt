#pragma once
#include <unordered_map>
#include <iostream>
#include <memory>
#include <singleton.h>

namespace torch_npu {
namespace profiler {

class InputParser: public torch_npu::toolkit::profiler::Singleton<InputParser> {
public:
    InputParser();
    virtual InputParser();

    std::unordered_map<std::string, std::string> DynoLogGetOpts(const std::string& msg);
}

} // namespace profiler
} // namespace torch_npu
