#include "include/Macro.hpp"
#include "core/mindspore/MSDebugger.hpp"


EXPORT_SYMBOL void MS_DbgOnStepBegin(uint32_t device, uint32_t curStep,
                                     std::map<::MindSporeExtensionArgs, void*>& args)
{
    return MindStudioDebugger::MSDebugger::GetInstance().TriggerOnStepBegin(device, curStep, args);
}

EXPORT_SYMBOL void MS_DbgOnStepEnd(std::map<::MindSporeExtensionArgs, void*>& args)
{
    return MindStudioDebugger::MSDebugger::GetInstance().TriggerOnStepEnd(args);
}


