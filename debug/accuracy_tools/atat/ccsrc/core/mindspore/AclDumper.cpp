#include <map>

#include "include/Macro.hpp"
#include "utils/FileUtils.hpp"
#include "utils/AclFuncCall.hpp"
#include "base/ErrorInfos.hpp"
#include "AclDumper.hpp"

namespace MindStudioDebugger {

constexpr char* kAclDumpScene = "dump_scene";
constexpr char* kSceneNormal = "normal";
constexpr char* kSceneException ="lite_exception";

constexpr char* kAclDumpPath = "dump_path";
constexpr char* kAclDumpStep = "dump_step";

constexpr char* kAclDumpList = "dump_list";
constexpr char* kAclDumpLayer = "layer";
constexpr char* kAclDumpModel = "model_name";

constexpr char* kAclDumpMode = "dump_mode";
constexpr char* kAclModeInput = "input";
constexpr char* kAclModeOutput = "output";
constexpr char* kAclModeAll = "all";

constexpr char* kAclDumpOpSwitch = "dump_op_switch";
constexpr char* kAclDumpDebug = "dump_debug";
constexpr char* kAclSwitchOn = "on";
constexpr char* kAclSwitchOff = "off";

constexpr char* kAclDumpData = "dump_data";
constexpr char* kAclDumpTensor = "tensor";
constexpr char* kAclDumpStats = "stats";

constexpr char* kAclDumpStatsOpt = "dump_stats";
constexpr char* kAclDumpStatsMax = "max";
constexpr char* kAclDumpStatsMin = "min";
constexpr char* kAclDumpStatsL2Norm = "l2norm";

inline std::string GenAclJsonPath(const std::string& dumpPath, uint32_t device)
{
    return std::move(dumpPath + "/acl_dump_" + std::to_string(device) + ".json");
}

/* 这里几个转换函数，映射和DebuggerConfigFieldMap类似，但是此处是对接ACL规则的，本质上不是一回事，因此单写一套 */
static std::string GenDumpInoutString(DebuggerDataInOut mode)
{
    static std::map<DebuggerDataInOut, std::string> dumpModeMap = {
        {DebuggerDataInOut::INOUT_INPUT, kAclModeInput},
        {DebuggerDataInOut::INOUT_OUTPUT, kAclModeOutput},
        {DebuggerDataInOut::INOUT_BOTH, kAclModeAll},
    };

    auto it = dumpModeMap.find(mode);
    if (it == dumpModeMap.end()) {
        return std::move(kAclModeAll);
    } else {
        return std::move(it->second);
    }
}

static std::vector<std::string> GenStatsOptions(const std::vector<DebuggerSummaryOption>& options)
{
    static std::map<DebuggerSummaryOption, std::string> summaryOptMap = {
        {DebuggerSummaryOption::MAX, kAclModeInput},
        {DebuggerSummaryOption::MIN, kAclModeOutput},
        {DebuggerSummaryOption::L2NORM, kAclDumpStatsL2Norm},
    };

    std::vector<std::string> output;
    for (auto& ele : options) {
        auto it = summaryOptMap.find(ele);
        if (it != summaryOptMap.end()) {
            output.emplace_back(it->second);
        }
    }
    return std::move(output);
}

bool AclDumper::IsIterNeedDump(uint32_t iterId)
{
    const DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    const std::vector<uint32_t> steps = cfg.GetStepRange();
    return cfg.IsDebuggerEnable() && std::find(steps.begin(), steps.end(), iterId) != steps.end();
}

AclDumper::AclDumper()
{
    MSDebugger::GetInstance().RegisterDebuggerTask(this);
}

DebuggerErrno AclDumper::AclDumpGenTensorJson(std::shared_ptr<const DumpTensorCfg> dumpTensorCfg, uint32_t device,
                                              uint32_t curStep, const std::vector<std::string>& kernels)
{
    nlohmann::json aclDumpJson;
    bool needDump = AclDumper::IsIterNeedDump(curStep);

    aclDumpJson[kAclDumpScene] = kSceneNormal;
    aclDumpJson[kAclDumpPath] = needDump ? dumpPath + "/" + std::to_string(curStep) : dumpPath;
    aclDumpJson[kAclDumpMode] = GenDumpInoutString(dumpTensorCfg->inout);
    aclDumpJson[kAclDumpData] = kAclDumpTensor;
    aclDumpJson[kAclDumpList] = nlohmann::json::array();
    aclDumpJson[kAclDumpOpSwitch] = kAclSwitchOn;

    if (!needDump) {
        /* 这里沿用mindspore框架的方案，用一个大数0x7FFFFFFF表示不需要dump；这个方案非常奇怪，后续可以看下能否优化 */
        aclDumpJson[kAclDumpStep] = std::to_string(INT_MAX);
    } else {
        std::vector<std::string> kernelsList = dumpTensorCfg->kernels.GenRealKernelList(kernels);
        aclDumpJson[kAclDumpList].push_back({{kAclDumpLayer, kernelsList}});
    }

    nlohmann::json content = {{"dump", aclDumpJson}};
    return FileUtils::DumpJson(GenAclJsonPath(dumpPath, device), content);
}

DebuggerErrno AclDumper::AclDumpGenStatJson(std::shared_ptr<const StatisticsCfg> statisticsCfg, uint32_t device,
                                            uint32_t curStep, const std::vector<std::string>& kernels)
{
    nlohmann::json aclDumpJson;
    bool needDump = AclDumper::IsIterNeedDump(curStep);

    aclDumpJson[kAclDumpScene] = std::string(kSceneNormal);
    aclDumpJson[kAclDumpPath] = needDump ? dumpPath + "/" + std::to_string(curStep) : dumpPath;
    aclDumpJson[kAclDumpMode] = GenDumpInoutString(statisticsCfg->inout);
    aclDumpJson[kAclDumpList] = nlohmann::json::array();
    aclDumpJson[kAclDumpOpSwitch] = kAclSwitchOn;

    /* 如果需要host侧分析，下给acl的任务还是dump tensor，然后在host侧转成统计量 */
    if (!hostAnalysisOpt.empty()) {
        aclDumpJson[kAclDumpData] = kAclDumpTensor;
    } else {
        aclDumpJson[kAclDumpData] = kAclDumpStats;
        aclDumpJson[kAclDumpStatsOpt] = GenStatsOptions(statisticsCfg->summaryOption);
    }
    
    if (!needDump) {
        /* 这里沿用mindspore框架的方案，用一个大数0x7FFFFFFF表示不需要dump；这个方案非常奇怪，后续可以看下能否优化 */
        aclDumpJson[kAclDumpStep] = std::to_string(INT_MAX);
    } else {
        std::vector<std::string> kernelsList = statisticsCfg->kernels.GenRealKernelList(kernels);
        aclDumpJson[kAclDumpList].push_back({{kAclDumpLayer, kernelsList}});
    }

    nlohmann::json content = {{"dump", aclDumpJson}};
    return FileUtils::DumpJson(GenAclJsonPath(dumpPath, device), content);
}

DebuggerErrno AclDumper::AclDumpGenOverflowJson(std::shared_ptr<const OverflowCheckCfg> overflowCfg, uint32_t device,
                                                uint32_t curStep)
{
    nlohmann::json aclDumpJson;
    std::string fullDumpPath = dumpPath + "/" + std::to_string(curStep);
    DebuggerErrno ret = FileUtils::CreateDir(fullDumpPath, true);
    if (ret != DebuggerErrno::OK) {
        return ret;
    }

    aclDumpJson[kAclDumpPath] =  fullDumpPath;
    aclDumpJson[kAclDumpDebug] = kAclSwitchOn;

    nlohmann::json content = {{"dump", aclDumpJson}};
    return FileUtils::DumpJson(GenAclJsonPath(dumpPath, device), content);
}

static DebuggerErrno InitAcl()
{
    nlohmann::json aclInitJson;
    std::string aclInitJsonPath = FileUtils::GetAbsPath("./aclinit.json");
    aclInitJson["err_msg_mode"] = "1";
    FileUtils::DumpJson(aclInitJsonPath, aclInitJson);
    aclError ret;
    try {
        ret = CALL_ACL_API(aclInit, aclInitJsonPath.c_str());
    } catch (const std::runtime_error& e) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_DEPENDENCY_NOT_FIND,
                                        "Cannot find function aclInit.");
        return DebuggerErrno::ERROR_DEPENDENCY_NOT_FIND;
    }

    /* 此处框架可能会初始化，如果报重复初始化错误，忽略即可 */
    if (ret != ACL_SUCCESS && ret != ACL_ERROR_REPEAT_INITIALIZE) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_EXTERNAL_API_ERROR,
                                        "Failed to init acl(" + std::to_string(ret) + ").");
        return DebuggerErrno::ERROR_EXTERNAL_API_ERROR;
    }

    return DebuggerErrno::OK;
}

int32_t AclDumpCallBack(const acldumpChunk* chunk, int32_t len)
{
    AclDumper& dumper = AclDumper::GetInstance();
    dumper.OnAclDumpCallBack(chunk, len);
    return 0;
}

bool AclDumper::Initialize()
{
    DebuggerErrno ret;
    aclError aclRet;
    const DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    std::shared_ptr<const StatisticsCfg> statsCfg = cfg.GetStatisticsCfg();

    ret = InitAcl();
    if (ret != DebuggerErrno::OK) {
        return false;
    }

    dumpPath = cfg.GetOutputPath();
    if (statsCfg != nullptr && ELE_IN_VECTOR(statsCfg->summaryOption, DebuggerSummaryOption::MD5)) {
        hostAnalysisOpt = {DebuggerSummaryOption::MD5};
        /* 上面aclInit成功，此处认为acldumpRegCallback符号也存在，不会抛出异常 */
        aclRet = CALL_ACL_API(acldumpRegCallback, AclDumpCallBack, 0);
        if (aclRet != ACL_SUCCESS) {
            ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_EXTERNAL_API_ERROR,
                                            "Failed to register acldump callback(" + std::to_string(aclRet) + ").");
            return false;
        }
    }
    return true;
}

void AclDumper::OnAclDumpCallBack(const acldumpChunk* chunk, int32_t len)
{
    auto it = dataProcessors.find(chunk->fileName);
    if (it == dataProcessors.end()) {
        dataProcessors[chunk->fileName] = std::move(AclDumpDataProcessor(chunk->fileName, hostAnalysisOpt));
    }

    AclDumpDataProcessor& processor = dataProcessors[chunk->fileName];
    DebuggerErrno ret = processor.PushData(chunk);
    if (ret != DebuggerErrno::OK) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, ret,
                                        "Failed to push data " + std::string(chunk->fileName) + ".");
    }

    if (!processor.IsCompleted()) {
        return;
    }

    ret = processor.DumpToDisk();
    dataProcessors.erase(std::string(chunk->fileName));
    if (ret != DebuggerErrno::OK) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, ret,
                                        "Failed to write data " + std::string(chunk->fileName) + " to disk.");
    }
}

void AclDumper::OnStepBeginDbg(::MindSporeExectionMode mode, uint32_t device, uint32_t curStep,
                                const std::vector<std::string>& kernels)
{
    DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    if (!cfg.IsDebuggerEnable() || IsKbkMode(mode) || cfg.GetDebugLevel() != DebuggerLevel::L2) {
        /* acldump只用于L2+非kbk场景 */
        return;
    }

    if (!initialized) {
        if(!Initialize()) {
            ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR,
                                            "AclDumper initialization failed.");
            return;
        }
        initialized = true;
    } 

    /* 和acl dump相关的三个任务 */
    std::shared_ptr<const DumpTensorCfg> dumpTensorCfg = cfg.GetDumpTensorCfg();
    std::shared_ptr<const StatisticsCfg> statisticsCfg = cfg.GetStatisticsCfg();
    std::shared_ptr<const OverflowCheckCfg> overflowCheckCfg = cfg.GetOverflowCheckCfg();

    /* 当前只能三选一 */
    DebuggerErrno ret = DebuggerErrno::ERROR;
    if (dumpTensorCfg != nullptr) { 
        ret = AclDumpGenTensorJson(dumpTensorCfg, device, curStep, kernels);
    } else if (statisticsCfg != nullptr) {
        ret = AclDumpGenStatJson(statisticsCfg, device, curStep, kernels);
    } else if (overflowCheckCfg != nullptr) {
        ret = AclDumpGenOverflowJson(overflowCheckCfg, device, curStep);
    }

    if (ret != DebuggerErrno::OK) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, ret,
                                        "AclDumper failed to generate cfg file.");
        return;
    }

    aclError aclRet;
    aclRet = CALL_ACL_API(aclmdlInitDump);
    if (aclRet != ACL_SUCCESS) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_EXTERNAL_API_ERROR,
                                        "Failed to enable acldump(" + std::to_string(aclRet) + ").");
        return;
    }

     CALL_ACL_API(aclmdlSetDump, GenAclJsonPath(dumpPath, device).c_str());
    if (aclRet != ACL_SUCCESS) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_EXTERNAL_API_ERROR,
                                        "Failed to enable acldump(" + std::to_string(aclRet) + ").");
        return;
    }

    aclDumpHasSet = true;
    return;
}

void AclDumper::OnStepEndDbg(::MindSporeExectionMode mode)
{
    if (!aclDumpHasSet) {
        return;
    }

    aclError aclRet = CALL_ACL_API(aclmdlFinalizeDump);
    if (aclRet != ACL_SUCCESS) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_EXTERNAL_API_ERROR,
                                        "Failed to finalize acldump(" + std::to_string(aclRet) + ").");

    }

    aclDumpHasSet = false;
}

}