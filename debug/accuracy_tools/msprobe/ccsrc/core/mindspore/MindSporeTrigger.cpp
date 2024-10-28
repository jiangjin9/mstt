#include "include/Macro.hpp"
#include "base/ErrorInfos.hpp"
#include "MindSporeTrigger.hpp"
#include "MSAclDumper.hpp"

namespace MindStudioDebugger {

bool MindSporeTrigger::stepBeginFlag = false;

void MindSporeTrigger::TriggerOnStepBegin(uint32_t device, uint32_t curStep, ExtArgs& args)
{
    DEBUG_FUNC_TRACE();
    CLEAN_ERROR_INFO_CACHE();

    MSAclDumper::GetInstance().OnStepBegin(device, curStep, args);
    stepBeginFlag = true;

    CLEAN_ERROR_INFO_CACHE();
    return;
}

void MindSporeTrigger::TriggerOnStepEnd(ExtArgs& args)
{
    DEBUG_FUNC_TRACE();
    CLEAN_ERROR_INFO_CACHE();

    if (!stepBeginFlag) {
        return;
    }
    MSAclDumper::GetInstance().OnStepEnd(args);
    stepBeginFlag = false;

    CLEAN_ERROR_INFO_CACHE();
    return;
}

}