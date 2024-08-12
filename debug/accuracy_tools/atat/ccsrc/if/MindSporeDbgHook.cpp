#include "include/Macro.hpp"
#include "core/mindspore/MSDebugger.hpp"


EXPORT_SYMBOL void MS_OnStepBeginDbg(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                       const std::vector<std::string>& kernels)
{
    return MindStudioDebugger::MSDebugger::GetInstance().TriggerOntepBegin(mode, device, curStep, kernels);
}

EXPORT_SYMBOL void MS_OnStepEndDbg(::MindSporeExectionMode mode)
{
    return MindStudioDebugger::MSDebugger::GetInstance().TriggerOnStepEnd(mode);
}


