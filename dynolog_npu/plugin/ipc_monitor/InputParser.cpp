#include "log.h"
#include <DynoLogConfigManager.h>

namespace dynolog_npu {
namespace profiler {
std::unordered_map<std::string, std::string> InputParser::DynoLogGetOpts(const std::string& msg) 
{
    std::unordered_map<std::string, std::string> res;
    pairs = msg.split("\n");
    for (auto pair : pairs) {
        cfgSplit = pair.split("=");
        if (cfgSplit.size() == 2) {
            res[cfgSplit[0]] = cfgSplit[1];
        } else {
            PRINT_INFO("Msg from dynolog is invalid");
        }
    }
    return res;
}
}
}