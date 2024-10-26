#include "include/Macro.hpp"
#include "include/ExtArgs.hpp"
#include "core/mindspore/MindSporeTrigger.hpp"

EXPORT_SYMBOL void MS_DbgOnStepBegin(uint32_t device, uint32_t curStep,
                                     std::map<MindStudioDebugger::MindStudioExtensionArgs, const void*>& args)
{
    return MindStudioDebugger::MindSporeTrigger::TriggerOnStepBegin(device, curStep, args);
}

EXPORT_SYMBOL void MS_DbgOnStepEnd(std::map<MindStudioDebugger::MindStudioExtensionArgs, const void*>& args)
{
    return MindStudioDebugger::MindSporeTrigger::TriggerOnStepEnd(args);
}


