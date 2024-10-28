#pragma once

#include <string>
#include <vector>

#include "core/PrecisionDebugger.hpp"

namespace MindStudioDebugger {

class PTAclDumper : public PrecisionDbgTaskBase {
public:
    static PTAclDumper& GetInstance() {
        static PTAclDumper instance_;
        return instance_;
    }

    std::string Name() const override {return "PyTorch AclDumper";}
    bool Condition(const DebuggerConfig& cfg) const override {
        return cfg.GetFramework() == DebuggerFramework::FRAMEWORK_PYTORCH &&
               cfg.GetDebugLevel() == DebuggerLevel::L2;
    }

    void Initialize(const DebuggerConfig& cfg) override;
    void OnStart() override;
    void OnStop() override;
    void OnStep(uint32_t curStep) override;
    void OnCompileFinish(std::vector<std::string> grapFiles);

private:
    PTAclDumper() = default;
    ~PTAclDumper() = default;
    explicit PTAclDumper(const PTAclDumper &obj) = delete;
    PTAclDumper& operator=(const PTAclDumper &obj) = delete;
    explicit PTAclDumper(PTAclDumper &&obj) = delete;
    PTAclDumper& operator=(PTAclDumper &&obj) = delete;

    bool controlledByFrontend{false};
    std::vector<std::string> allKernelsList;
};

}