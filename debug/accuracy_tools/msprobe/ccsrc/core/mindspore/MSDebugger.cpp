#include "include/Macro.hpp"
#include "base/ErrorInfos.hpp"
#include "MSDebugger.hpp"

namespace MindStudioDebugger {

void MSDebugger::RegisterDebuggerTask(MSDbgTaskBase* task)
{
    DEBUG_FUNC_TRACE();
    std::vector<MSDbgTaskBase *>::iterator iter;

    for (iter = subDebuggers.begin(); iter != subDebuggers.end(); ++iter) {
        if (*iter == task) {
            return;
        }
    }

    for (iter = subDebuggers.begin(); iter != subDebuggers.end(); ++iter) {
        if ((*iter)->Priority() > task->Priority()) {
            break;
        }
    }

    subDebuggers.insert(iter, task);
    LOG_DEBUG("MSDebugger: " + task->Name() + " registered.");
    return;
}

void MSDebugger::UnRegisterDebuggerTask(MSDbgTaskBase* task)
{
    DEBUG_FUNC_TRACE();
    for (auto iter = subDebuggers.begin(); iter != subDebuggers.end(); iter++) {
        if (*iter == task) {
            LOG_DEBUG("MSDebugger: " + task->Name() + " unregistered.");
            subDebuggers.erase(iter);
            return;
        }
    }

    return;
}

void MSDebugger::TriggerOnStepBegin(uint32_t device, uint32_t curStep, std::map<::MindSporeExtensionArgs, void*>& args)
{
    DEBUG_FUNC_TRACE();
    if (!enable_) {
        return;
    }
    CLEAN_ERROR_INFO_CACHE();
    for (auto task : subDebuggers) {
        task->DbgOnStepBegin(device, curStep, args);
    }
    stepBeginFlag = true;
    CLEAN_ERROR_INFO_CACHE();
    return;
}

void MSDebugger::TriggerOnStepEnd(std::map<::MindSporeExtensionArgs, void*>& args)
{
    DEBUG_FUNC_TRACE();
    if (!enable_ && !stepBeginFlag) {
        return;
    }
    CLEAN_ERROR_INFO_CACHE();
    for (auto task : subDebuggers) {
        task->DbgOnStepEnd(args);
    }
    stepBeginFlag = false;
    CLEAN_ERROR_INFO_CACHE();
    return;
}

void MSDbgTaskBase::Register()
{
    MSDebugger::GetInstance().RegisterDebuggerTask(this);
}

}