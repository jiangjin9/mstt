#include <cstring>

#include "base/ErrorInfos.hpp"
#include "base/DebuggerConfig.hpp"
#include "mindspore/MSDebugger.hpp"
#include "third_party/ACL/AclApi.hpp"
#include "PrecisionDebugger.hpp"

namespace MindStudioDebugger {

int32_t PrecisionDebugger::Initialize(const std::string& framework, const std::string& cfgFile)
{
    DEBUG_FUNC_TRACE();
    int32_t ret = DebuggerConfig::GetInstance().LoadConfig(framework, cfgFile);
    if (ret != 0) {
        return ret;
    }

    if(AscendApi::LoadAclApi() != DebuggerErrno::OK) {
        return -1;
    }

    initialized = true;
    return 0;
}

void PrecisionDebugger::Start()
{
    DEBUG_FUNC_TRACE();
    if (!initialized) {
        return;
    }

    enable = true;
    if (DebuggerConfig::GetInstance().GetFramework() == DebuggerFramework::FRAMEWORK_MINDSPORE) {
        MSDebugger::GetInstance().SetEnable(true);
    }
}

void PrecisionDebugger::Stop()
{
    DEBUG_FUNC_TRACE();
    if (!initialized) {
        return;
    }

    enable = false;
    if (DebuggerConfig::GetInstance().GetFramework() == DebuggerFramework::FRAMEWORK_MINDSPORE) {
        MSDebugger::GetInstance().SetEnable(false);
    }
}

void PrecisionDebugger::Step()
{
    DEBUG_FUNC_TRACE();
    if (!initialized) {
        return;
    }

    if (curStep == UINT32_MAX) {
        throw std::runtime_error("Step over upper limit(4294967295).");
    }
    curStep++;
}

void PrecisionDebugger::Step(uint32_t step)
{
    DEBUG_FUNC_TRACE();
    if (!initialized) {
        return;
    }

    if (step > UINT32_MAX - curStep) {
        throw std::runtime_error("Step over upper limit(4294967295).");
    }
    curStep += step;
}

}