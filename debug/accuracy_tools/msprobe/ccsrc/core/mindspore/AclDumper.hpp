#pragma once

#include <string>
#include <vector>
#include <map>
#include <memory>

#include "base/DebuggerConfig.hpp"
#include "MSDebugger.hpp"
#include "AclDumpDataProcessor.hpp"

namespace MindStudioDebugger {

class AclDumper : public MSDbgTaskBase {
public:
    static AclDumper& GetInstance() {
        static AclDumper instance_;
        return instance_;
    }

    static bool IsIterNeedDump(uint32_t iterId);

    std::string Name() override {return "MindSpore-AclDumper";}

    void DbgOnStepBegin(uint32_t device, uint32_t curStep, std::map<::MindSporeExtensionArgs, void*>& args) override;
    void DbgOnStepEnd(std::map<::MindSporeExtensionArgs, void*>& args) override;
    void OnAclDumpCallBack(const acldumpChunk* chunk, int32_t len);

private:
    AclDumper() = default;
    ~AclDumper() = default;
    explicit AclDumper(const AclDumper &obj) = delete;
    AclDumper& operator=(const AclDumper &obj) = delete;
    explicit AclDumper(AclDumper &&obj) = delete;
    AclDumper& operator=(AclDumper &&obj) = delete;

    DebuggerErrno Initialize();
    DebuggerErrno AclDumpGenTensorJson(std::shared_ptr<const DumpTensorCfg> dumpTensorCfg, uint32_t device,
                                       uint32_t curStep, const std::vector<std::string>& kernels);
    DebuggerErrno AclDumpGenStatJson(std::shared_ptr<const StatisticsCfg> statisticsCfg, uint32_t device,
                                     uint32_t curStep, const std::vector<std::string>& kernels);
    DebuggerErrno AclDumpGenOverflowJson(std::shared_ptr<const OverflowCheckCfg> overflowCfg, uint32_t device,
                                         uint32_t curStep);
    bool initialized{false};
    bool aclDumpHasSet{false};
    std::string foreDumpPath;
    std::vector<DebuggerSummaryOption> hostAnalysisOpt;
    std::map<std::string, std::shared_ptr<AclDumpDataProcessor>> dataProcessors;
};

}