
#include <stdlib.h>

#include "include/ExtArgs.hpp"
#include "utils/FileUtils.hpp"
#include "base/ErrorInfos.hpp"
#include "base/DebuggerConfig.hpp"
#include "core/PrecisionDebugger.hpp"
#include "core/AclDumper.hpp"
#include "core/GeGraphParser.hpp"
#include "PTAclDumper.hpp"

namespace MindStudioDebugger {

void PTAclDumper::Initialize(const DebuggerConfig& cfg)
{
    DEBUG_FUNC_TRACE();
    std::shared_ptr<const DumpTensorCfg> dumpTensorCfg = cfg.GetDumpTensorCfg();
    std::shared_ptr<const StatisticsCfg> statisticsCfg = cfg.GetStatisticsCfg();

    if ((dumpTensorCfg != nullptr && !dumpTensorCfg->scope.empty()) ||
        (statisticsCfg != nullptr && !statisticsCfg->scope.empty())) {
            controlledByFrontend = true;
    }
}

void PTAclDumper::OnStart()
{
    DEBUG_FUNC_TRACE();

    if (controlledByFrontend) {
        return;
    }

    int32_t rank = DebuggerConfig::GetInstance().GetRankId();
    if (rank < 0) {
        rank = 0;
    }

    uint32_t curStep = PrecisionDebugger::GetInstance().GetCurStep();
    ExtArgs args;
    if (!allKernelsList.empty()) {
        AddExtArg(args, MindStudioExtensionArgs::ALL_KERNEL_NAMES, allKernelsList);
    }
    AclDumper::GetInstance().SetDump(rank, curStep, args);
    return;
}

void PTAclDumper::OnStop()
{
    DEBUG_FUNC_TRACE();

    if (controlledByFrontend) {
        return;
    }

    ExtArgs args;
    AclDumper::GetInstance().FinalizeDump(args);

    /* 如果调step后立即调stop，最后一步的结果是空的，为了避免造成疑惑，将其删除 */
    uint32_t curStep = PrecisionDebugger::GetInstance().GetCurStep();
    std::string lastDir = AclDumper::GetInstance().GetDumpPath(curStep);
    if(!lastDir.empty() && FileUtils::ListAll(lastDir, 1).empty()) {
        LOG_DEBUG("Delete redundant directories " + lastDir);
        FileUtils::DeleteDir(lastDir, true);
    }
}

void PTAclDumper::OnStep(uint32_t curStep)
{
    DEBUG_FUNC_TRACE();

    if (controlledByFrontend) {
        return;
    }

    ExtArgs args;
    AclDumper::GetInstance().FinalizeDump(args);
    int32_t rank = DebuggerConfig::GetInstance().GetRankId();
    if (rank < 0) {
        rank = 0;
    }
    if (!allKernelsList.empty()) {
        AddExtArg(args, MindStudioExtensionArgs::ALL_KERNEL_NAMES, allKernelsList);
    }
    AclDumper::GetInstance().SetDump(rank, curStep, args);
    return;
}

void PTAclDumper::OnCompileFinish(std::vector<std::string> grapFiles)
{
    DEBUG_FUNC_TRACE();

    if (controlledByFrontend) {
        return;
    }

    /* 如果在compile之前调用start，会触发一次不支持算子名正则匹配的dump，此时根据配置判断是否需要重新下发 */
    bool needReStart = false;
    const DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    std::shared_ptr<const DumpTensorCfg> dumpTensorCfg = cfg.GetDumpTensorCfg();
    std::shared_ptr<const StatisticsCfg> statisticsCfg = cfg.GetStatisticsCfg();

    if ((dumpTensorCfg != nullptr && dumpTensorCfg->matcher.needAllKernels()) ||
        (statisticsCfg != nullptr && statisticsCfg->matcher.needAllKernels())) {
            needReStart = true;
    }

    if (!needReStart) {
        return;
    }

    GeGraphParser parser = GeGraphParser(grapFiles);
    allKernelsList = parser.GetAllKernels();
    if (allKernelsList.empty()) {
        return;
    }

    uint32_t curStep = PrecisionDebugger::GetInstance().GetCurStep();
    OnStep(curStep);

    return;
}

__attribute__((constructor)) void RegisterPTAclDumper()
{
    PTAclDumper::GetInstance().Register();
}

}