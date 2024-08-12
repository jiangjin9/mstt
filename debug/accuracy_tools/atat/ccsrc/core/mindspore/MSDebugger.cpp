#include "MSDebugger.hpp"

namespace MindStudioDebugger {

void MSDebugger::RegisterDebuggerTask(MSDbgTaskBase* task)
{
    std::vector<MSDbgTaskBase *>::iterator iter;
    for (auto iter = subDebuggers.begin(); iter != subDebuggers.end(); iter++) {
        if ((*iter)->priority() > task->priority()) {
            break;
        }
    }

    subDebuggers.insert(iter, task);
    return;
}

void MSDebugger::UnRegisterDebuggerTask(MSDbgTaskBase* task)
{
    std::vector<MSDbgTaskBase *>::iterator iter;
    for (auto iter = subDebuggers.begin(); iter != subDebuggers.end(); iter++) {
        if (*iter == task) {
            subDebuggers.erase(iter);
            return;
        }
    }

    return;
}

void MSDebugger::TriggerOntepBegin(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                                   const std::vector<std::string>& kernels)
{
    for (auto task : subDebuggers) {
        task->OnStepBeginDbg(mode, device, curStep, kernels);
    }
}

void MSDebugger::TriggerOnStepEnd(::MindSporeExectionMode mode)
{
    for (auto task : subDebuggers) {
        task->OnStepEndDbg(mode);
    }
}

}