#pragma once

#include <string>
#include <vector>
#include <map>

#include "base/DebuggerConfig.hpp"
#include "MSDebugger.hpp"
#include "AclDumpDataProcessor.hpp"

namespace MindStudioDebugger {

class AclDumper : MSDbgTaskBase {
public:
    static AclDumper& GetInstance() {
        static AclDumper instance_;
        return instance_;
    }
    ~AclDumper() = default;

    static bool IsIterNeedDump(uint32_t iterId);

    void OnStepBeginDbg(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                        const std::vector<std::string>& kernels) override;
    void OnStepEndDbg(::MindSporeExectionMode mode) override;
    void OnAclDumpCallBack(const acldumpChunk* chunk, int32_t len);

    AclDumper();
private:
    explicit AclDumper(const AclDumper &obj) = delete;
    AclDumper& operator=(const AclDumper &obj) = delete;
    explicit AclDumper(AclDumper &&obj) = delete;
    AclDumper& operator=(AclDumper &&obj) = delete;

    bool Initialize();
    DebuggerErrno AclDumpGenTensorJson(std::shared_ptr<const DumpTensorCfg> dumpTensorCfg, uint32_t device,
                                       uint32_t curStep, const std::vector<std::string>& kernels);
    DebuggerErrno AclDumpGenStatJson(std::shared_ptr<const StatisticsCfg> statisticsCfg, uint32_t device,
                                     uint32_t curStep, const std::vector<std::string>& kernels);
    DebuggerErrno AclDumpGenOverflowJson(std::shared_ptr<const OverflowCheckCfg> overflowCfg, uint32_t device,
                                         uint32_t curStep);
    bool initialized{false};
    bool aclDumpHasSet{false};
    std::string dumpPath;
    std::vector<DebuggerSummaryOption> hostAnalysisOpt;
    std::map<std::string, AclDumpDataProcessor> dataProcessors;
};

}