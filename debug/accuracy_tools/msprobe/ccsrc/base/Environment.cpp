#include "utils/CPythonUtils.hpp"
#include "DebuggerConfig.hpp"
#include "Environment.hpp"

namespace MindStudioDebugger {
namespace Environment {

static int32_t GetRankID_PT()
{
    /*  if torch.distributed.is_initialized():
     *     return torch.distributed.get_rank()
     */
    CPythonUtils::PythonObject torch = CPythonUtils::PythonObject::Import("torch");
    if (!torch.IsModule()) {
        return -1;
    }

    CPythonUtils::PythonObject distributed = torch.Get("distributed");
    if (distributed.IsNone()) {
        return -1;
    }

    CPythonUtils::PythonObject isInitialized = distributed.Get("is_initialized");
    if (!isInitialized()) {
        return -1;
    }

    CPythonUtils::PythonObject getRank = distributed.Get("get_rank");
    CPythonUtils::PythonObject rank = getRank();
    if (!rank.IsNumber()) {
        return -1;
    }

    int32_t id;
    if (rank.To(id) != 0) {
        return -1;
    }
    return id;
}

static int32_t GetRankID_MS()
{
    constexpr const char* kRankId = "RANK_ID";
    char* rankIdEnv =  getenv(kRankId);
    if (rankIdEnv == nullptr) {
        return -1;
    }

    std::string rankId(rankIdEnv);
    std::istringstream iss(rankId);
    int32_t id = -1;
    if (!(iss >> id) || id < 0) {
        return -1;
    }

    return id;
}

int32_t GetRankID()
{
    if (!DebuggerConfig::GetInstance().IsCfgLoaded()) {
        return -1;
    }

    static int32_t id = -1;
    if (id >= 0) {
        return id;
    }

    if (DebuggerConfig::GetInstance().GetFramework() == DebuggerFramework::FRAMEWORK_PYTORCH) {
        id = GetRankID_PT();
    } else if (DebuggerConfig::GetInstance().GetFramework() == DebuggerFramework::FRAMEWORK_MINDSPORE) {
        id = GetRankID_MS();
    }

    return id;
}

}
}