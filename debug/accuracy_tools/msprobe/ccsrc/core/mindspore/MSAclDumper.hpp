#pragma once

#include <string>

#include "include/ExtArgs.hpp"
#include "core/PrecisionDebugger.hpp"

namespace MindStudioDebugger {

class MSAclDumper : public PrecisionDbgTaskBase {
public:
    static MSAclDumper& GetInstance() {
        static MSAclDumper instance_;
        return instance_;
    }

    std::string Name() const override {return "MindSpore AclDumper";}
    bool Condition(const DebuggerConfig& cfg) const override {
        return cfg.GetFramework() == DebuggerFramework::FRAMEWORK_MINDSPORE &&
               cfg.GetDebugLevel() == DebuggerLevel::L2;
    }

    void OnStepBegin(uint32_t device, uint32_t curStep, ExtArgs& args);
    void OnStepEnd(ExtArgs& args);

private:
    MSAclDumper() = default;
    ~MSAclDumper() = default;
    explicit MSAclDumper(const MSAclDumper &obj) = delete;
    MSAclDumper& operator=(const MSAclDumper &obj) = delete;
    explicit MSAclDumper(MSAclDumper &&obj) = delete;
    MSAclDumper& operator=(MSAclDumper &&obj) = delete;
};

}