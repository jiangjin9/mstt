#pragma once

#include <cstdint>
#include <vector>
#include <string>
#include <map>
#include <type_traits>
#include <stdexcept>

enum class MindSporeExtensionArgs {
    ALL_KERNEL_NAMES = 0,         /* const std::vector<std::string> */
    IS_KBK = 1,                   /* bool */
    SET_DUMP_KERNEL_NAMES = 2,    /* const std::vector<std::string> */

    /* Add before this line */
    ARG_MAX,
};

namespace MindStudioDebugger {

class MSDbgTaskBase {
public:
    virtual void DbgOnStepBegin(uint32_t device, uint32_t curStep, std::map<::MindSporeExtensionArgs, void*>& args) {}
    virtual void DbgOnStepEnd(std::map<::MindSporeExtensionArgs, void*>& args) {}
    virtual void LaunchPreDbg() {}
    virtual void LaunchPostDbg() {}

    virtual std::string Name() {return "";}
    virtual uint32_t Priority() {return 100;}

    virtual void Register();

protected:
    /* 考虑到多线程场景安全性不明确，因此子类自行向MSDebugger自我注册，而不在基类统一注册 */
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

    void TriggerOnStepBegin(uint32_t device, uint32_t curStep, std::map<::MindSporeExtensionArgs, void*>& args);
    void TriggerOnStepEnd(std::map<::MindSporeExtensionArgs, void*>& args);

    void SetEnable(bool enable) {enable_ = enable;}

private:
    MSDebugger() = default;
    explicit MSDebugger(const MSDebugger &obj) = delete;
    MSDebugger& operator=(const MSDebugger &obj) = delete;
    explicit MSDebugger(MSDebugger &&obj) = delete;
    MSDebugger& operator=(MSDebugger &&obj) = delete;

    bool enable_{false};
    bool stepBeginFlag{false};
    std::vector<MSDbgTaskBase*> subDebuggers;
};

template <typename T>
T& ParseMindSporeHookArgsWithDef(std::map<::MindSporeExtensionArgs, void*>& args, ::MindSporeExtensionArgs id)
{
    static T defValue;
    auto it = args.find(id);
    if (it == args.end()) {
        return defValue;
    }

    return *(reinterpret_cast<T*>(it->second));
}

}