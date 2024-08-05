#pragma once

#include <cstdint>
#include <vector>
#include <string>

enum class MindSporeExectionMode {
    PYNATIVE_MODE,
    PYNATIVE_KBK_MODE,
    GRAPH_GE_MODE,
    GRAPH_KBK_MODE,
};

namespace MindStudioDebugger {

class MSDbgTaskBase {
public:
    virtual void OnStepBeginDbg(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                                const std::vector<std::string>& kernels) {}
    virtual void OnStepEndDbg(::MindSporeExectionMode mode) {}
    virtual void LaunchPreDbg() {}
    virtual void LaunchPostDbg() {}

    virtual uint32_t priority() {return 100;}

protected:
    /* 考虑到多线程场景安全性不明确，因此子类自行在构造函数的末尾向MSDebugger自我注册，而不在基类统一注册 */
    MSDbgTaskBase() = default;
    ~MSDbgTaskBase() = default;
};

class MSDebugger {
public:
    static MSDebugger& GetInstance() {
        static MSDebugger instance_;
        return instance_;
    }
    ~MSDebugger() = default;

    void RegisterDebuggerTask(MSDbgTaskBase* task);
    void UnRegisterDebuggerTask(MSDbgTaskBase* task);

    void TriggerOntepBegin(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                           const std::vector<std::string>& kernels);
    void TriggerOnStepEnd(::MindSporeExectionMode mode);

private:
    MSDebugger() = default;
    explicit MSDebugger(const MSDebugger &obj) = delete;
    MSDebugger& operator=(const MSDebugger &obj) = delete;
    explicit MSDebugger(MSDebugger &&obj) = delete;
    MSDebugger& operator=(MSDebugger &&obj) = delete;

    std::vector<MSDbgTaskBase*> subDebuggers;
};

inline bool IsKbkMode(::MindSporeExectionMode mode)
{
    return mode == ::MindSporeExectionMode::PYNATIVE_KBK_MODE || mode == ::MindSporeExectionMode::GRAPH_KBK_MODE;
}

}