#include <map>
#include <fstream>
#include <cstring>

#include "include/ErrorCode.hpp"
#include "include/Macro.hpp"
#include "utils/FileUtils.hpp"
#include "base/ErrorInfos.hpp"
#include "DebuggerConfig.hpp"
#include "DebuggerConfigFieldMap.hpp"

namespace MindStudioDebugger {

template<typename T>
DebuggerErrno ParseJsonBaseObj2Var(const nlohmann::json& content, const std::string& field, T& output,
                                   bool mandatory=false)
{
    nlohmann::json::const_iterator iter = content.find(field);
    if (iter == content.end()) {
        if (mandatory) {
            return DebuggerErrno::ERROR_FIELD_NOT_EXISTS;
        } else {
            return DebuggerErrno::OK;
        }
    }

    try {
        output = iter->get<T>();
        return DebuggerErrno::OK;
    } catch (const nlohmann::detail::type_error& e) {
        /* 数据类型不匹配异常 */
        return DebuggerErrno::ERROR_INVALID_FORMAT;
    }
}

template<typename T>
DebuggerErrno ParseJsonStringAndTrans(const nlohmann::json& content, const std::string& field,
                                const std::map<int32_t, std::string>& enum2name, T& output, bool mandatory=false) {
    DebuggerErrno ret;
    std::string value;

    ret = ParseJsonBaseObj2Var<std::string>(content, field, value, true);
    if (ret == DebuggerErrno::ERROR_FIELD_NOT_EXISTS && !mandatory) {
        return DebuggerErrno::OK;
    }

    if (ret != DebuggerErrno::OK) {
        return ret;
    }

    int32_t enumId = GetEnumIdFromName(enum2name, value);
    if (enumId == debuggerInvalidEnum) {
        return DebuggerErrno::ERROR_UNKNOWN_VALUE;
    }

    output = static_cast<T>(enumId);
    return DebuggerErrno::OK;
}

#define PARSE_OPTIONAL_FILED_CHECK_RET(content, field, type, output)                                                  \
    {                                                                                                                 \
        if (ParseJsonBaseObj2Var<type>(content, field, output) != DebuggerErrno::OK) {                                \
            LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE,                                                             \
                      "Field " + std::string(field) + " cannot be converted to "#type".");                            \
        }                                                                                                             \
    }

#define PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, field, type, transMap, output)                                  \
    {                                                                                                                 \
        if (ParseJsonStringAndTrans<type>(content, field, transMap, output) != DebuggerErrno::OK) {                   \
            LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE,                                                             \
                      "Value of field " + std::string(field) + " is unknown.");                                       \
        }                                                                                                             \
    }

void DebuggerCfgParseScope(const nlohmann::json& content, std::pair<std::string, std::string>& scope)
{
    std::vector<std::string> buf;
    DebuggerErrno ret = ParseJsonBaseObj2Var<std::vector<std::string>>(content, kScope, buf);
    if (ret != DebuggerErrno::OK) {
        LOG_ERROR(DebuggerErrno::ERROR_INVALID_FORMAT, "Scope should be empty or consist of two strings.");
        return;
    }

    if (buf.size() == 0) {
        return;
    }

    if (buf.size() != 2) {
        LOG_ERROR(DebuggerErrno::ERROR_INVALID_FORMAT, "Scope should be empty or consist of two strings.");
        return;
    }

    scope.first = buf.at(0);
    scope.second = buf.at(1);
    return;
}

/* 老规则此处只能指定一个task，新规则允许task列表，出于兼容性考虑，此处允许输入string或list格式 */
void CommonCfgParseTasks(const nlohmann::json& content, std::vector<DebuggerTaskType>& tasks)
{
    std::vector<std::string> taskNameList;
    std::string taskName;
    DebuggerErrno ret;

    ret = ParseJsonBaseObj2Var<std::string>(content, kTask, taskName, true);
    if (ret == DebuggerErrno::ERROR_FIELD_NOT_EXISTS) {
        ret = ParseJsonBaseObj2Var<std::vector<std::string>>(content, kTasks, taskNameList, true);
    } else {
        taskNameList.emplace_back(taskName);
    }

    if (ret != DebuggerErrno::OK) {
        LOG_ERROR(ret, "Value of filed task(s) should be string or list.");
        return;
    }

    for (auto& ele : taskNameList) {
        int32_t enumId = GetEnumIdFromName(TaskTypeEnum2Name, ele);
        if (enumId == debuggerInvalidEnum) {
            LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE, "Task " + ele + " is unknown.");
            return;
        }
        if (!ELE_IN_VECTOR(tasks, static_cast<DebuggerTaskType>(enumId))) {
            tasks.emplace_back(static_cast<DebuggerTaskType>(enumId));
        }
    }
    return;
}

constexpr char kRegexPrefix[] = "name-regex(";
constexpr char kRegexSuffix[] = ")";
constexpr size_t kRegexPrefixLen = sizeof(kRegexPrefix) - 1;
constexpr size_t kRegexSuffixLen = sizeof(kRegexSuffix) - 1;

void KernelListMatcher::Parse(const std::vector<std::string>& expressions)
{
    if (expressions.size() == 0) {
        matchAll = true;
        return;
    }
    for (auto& expression : expressions) {
        size_t len = expression.size();
        if (strncmp(expression.c_str(), kRegexPrefix, kRegexPrefixLen) == 0 &&
            strncmp(expression.c_str() + (len - kRegexSuffixLen), kRegexSuffix, kRegexSuffixLen) == 0) {
            /* name-regex(xxx)表示正则表达式*/
            regexList.emplace_back(expression.substr(kRegexPrefixLen, len - kRegexPrefixLen - kRegexSuffixLen));
        } else if (expression.find('/') == std::string::npos && expression.find("-op") == std::string::npos) {
            /* 表达式中不存在/也不存在-op则认为是算子类型 */
            typeNameList.emplace_back(expression);
        } else {
            /* 否则认为是full scope name */
            fullNameList.emplace_back(expression);
        }
    }
}

std::vector<std::string> KernelListMatcher::GenRealKernelList(const std::vector<std::string>& fullKernelList) const
{
    std::vector<std::string> output;
    /* 返回空列表表示全部dump，返回一个空字符串表示没有匹配上的，都不dump */
    if (matchAll) {
        return output;
    }

    output.reserve(fullNameList.size());
    std::copy(fullNameList.begin(), fullNameList.end(), output.begin());

    for (auto& kernel : fullKernelList) {
        for (auto& typeName : typeNameList) {
            if (kernel.find(typeName) != std::string::npos) {
                output.emplace_back(kernel);
            }
        }
        for (auto& reg : regexList) {
            if (std::regex_search(kernel, reg)) {
                output.emplace_back(kernel);
            }
        }
    }

    if (output.empty()) {
        output.emplace_back("");
        LOG_WARNING(DebuggerErrno::ERROR, "No kernel matches, so nothing will be dumped.");
    }

    return output;
}

void CommonCfg::Parse(const nlohmann::json& content)
{
    CommonCfgParseTasks(content, tasks);
    if (tasks.empty()) {
        return;
    }

    PARSE_OPTIONAL_FILED_CHECK_RET(content, kOutputPath, std::string, outputPath);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kRank, std::vector<std::uint32_t>, rank);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kStep, std::vector<std::uint32_t>, step);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kLevel, DebuggerLevel, DebuggerLevelEnum2Name, level);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kSeed, int32_t, seed);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kIsDeterministic, bool, isDeterministic);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kEnableDataloader, bool, enableDataloader);

    outputPath = FileUtils::GetAbsPath(outputPath);
}

void FreeBenchmarkCfg::Parse(const nlohmann::json& content)
{
    DebuggerCfgParseScope(content, scope);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kList, std::vector<std::string>, list);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kFuzzDevice, DebuggerDevType, DeviceTypeEnum2Name, fuzzDevice);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kPretMode, DebuggerPertMode, PertModeEnum2Name, pertMode);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kHandlerType, FreeBenchmarkHandlerType,
                                         FreeBenchmarkHandlerTypeEnum2Name, handlerType);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kFuzzLevel, DebuggerLevel, DebuggerLevelEnum2Name, fuzzLevel);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kFuzzStage, DebuggerDataDirection, DataDirectionEnum2Name,
                                         fuzzStage);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kIfPreheat, bool, ifPreheat);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kPreheatStep, uint32_t, preheatStep);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kMaxSample, uint32_t, maxSaple);
}

void DebuggerCfgParseDataMode(const nlohmann::json& content, DebuggerDataDirection& direction, DebuggerDataInOut& inout)
{
    std::vector<std::string> buf;
    bool fw, bw, in, out, all;

    direction = DebuggerDataDirection::DIRECTION_BOTH;
    inout = DebuggerDataInOut::INOUT_BOTH;
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kDataMode, std::vector<std::string>, buf);
    all = static_cast<bool>(std::find(buf.begin(), buf.end(), kDataModeAll) != buf.end());
    if (buf.empty() || all) {
        return;
    }

    fw = static_cast<bool>(std::find(buf.begin(), buf.end(), kDirectionForward) != buf.end());
    bw = static_cast<bool>(std::find(buf.begin(), buf.end(), kDirectionBackward) != buf.end());
    in = static_cast<bool>(std::find(buf.begin(), buf.end(), kInOutInput) != buf.end());
    out = static_cast<bool>(std::find(buf.begin(), buf.end(), kInOutOutput) != buf.end());

    /* 互补项都配或都不配都表示both，因此关注不同的场景就行 */
    if (fw != bw) {
        if (fw) {
            direction = DebuggerDataDirection::DIRECTION_FORWARD;
        } else {
            direction = DebuggerDataDirection::DIRECTION_BACKWARD;
        }
    }
    if (in != out) {
        if (in) {
            inout = DebuggerDataInOut::INOUT_INPUT;
        } else {
            inout = DebuggerDataInOut::INOUT_OUTPUT;
        }
    }
    return;
}

void StatisticsCfgParseSummary(const nlohmann::json& content, std::vector<DebuggerSummaryOption>& summaryOption)
{
    /* 老规则支持"statistics"或"md5"，新规则支持"max"/"min"/"l2norm"/"md5"组合，此处兼容 */
    DebuggerErrno ret;
    std::string mode = kStatistics;
    std::vector<std::string> modeListName;

    /* 若无该字段，认为是statistic，因此这里给mode设个默认值 */
    ret = ParseJsonBaseObj2Var<std::string>(content, kSummaryMode, mode);
    if (ret == DebuggerErrno::OK) {
        if (mode == kStatistics) {
            summaryOption.push_back(DebuggerSummaryOption::MAX);
            summaryOption.push_back(DebuggerSummaryOption::MIN);
            summaryOption.push_back(DebuggerSummaryOption::L2NORM);
        } else if (mode == kMd5) {
            summaryOption.push_back(DebuggerSummaryOption::MD5);
        } else {
            LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE, "Summary mode " + mode + " is unknown.");
        }
        return;
    }

    ret = ParseJsonBaseObj2Var<std::vector<std::string>>(content, kSummaryMode, modeListName);
    if (ret != DebuggerErrno::OK) {
        LOG_ERROR(ret, "Value of filed summary_mode should be string or list.");
        return;
    }

    /* 若有该字段但值为空，认为是statistic */
    if (modeListName.empty()) {
        summaryOption.push_back(DebuggerSummaryOption::MAX);
        summaryOption.push_back(DebuggerSummaryOption::MIN);
        summaryOption.push_back(DebuggerSummaryOption::L2NORM);
        return;
    }

    for (auto& ele : modeListName) {
        int32_t enumId = GetEnumIdFromName(SummaryOptionEnum2Name, ele);
        if (enumId == debuggerInvalidEnum) {
            LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE, "Summary mode " + ele + " is unknown.");
            return;
        }
        summaryOption.push_back(static_cast<DebuggerSummaryOption>(enumId));
    }

    return;
}

void StatisticsCfg::Parse(const nlohmann::json& content)
{
    std::vector<std::string> filter;
    DebuggerCfgParseScope(content, scope);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kList, std::vector<std::string>, filter);
    filter.erase(std::remove_if(filter.begin(), filter.end(),
                                [](const std::string& s) { return s.find_first_not_of(' ') == std::string::npos; }),
                                filter.end());
    list = std::move(filter);
    if (isKernelDump) {
        matcher.Parse(list);
    }
    DebuggerCfgParseDataMode(content, direction, inout);
    StatisticsCfgParseSummary(content, summaryOption);
}

void DumpTensorCfg::Parse(const nlohmann::json& content)
{
    std::vector<std::string> filter;
    DebuggerCfgParseScope(content, scope);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kList, std::vector<std::string>, filter);
    filter.erase(std::remove_if(filter.begin(), filter.end(),
                                [](const std::string& s) { return s.find_first_not_of(' ') == std::string::npos; }),
                                filter.end());
    list = std::move(filter);
    if (isKernelDump) {
        matcher.Parse(list);
    }
    DebuggerCfgParseDataMode(content, direction, inout);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kFileFormat, DebuggerDumpFileFormat, DumpFileFormatEnum2Name,
                                         fileFormat);
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kBackwardInput, std::vector<std::string>, backwardInput);
}

void OverflowCheckCfg::Parse(const nlohmann::json& content)
{
    PARSE_OPTIONAL_FILED_CHECK_RET(content, kOverflowNums, uint32_t, overflowNums);
    PARSE_OPTIONAL_FILED_TRANS_CHECK_RET(content, kCheckMode, DebuggerOpCheckLevel, OpCheckLevelEnum2Name, checkMode);
}

void DebuggerConfig::Reset()
{
    LOG_INFO("Reset configuration.");
    commonCfg = CommonCfg();
    freeBenchmarkCfg.reset();
    statisticCfg.reset();
    dumpTensorCfg.reset();
    overflowCheckCfg.reset();
    loaded = false;
}

void DebuggerConfig::Parse()
{
    std::ifstream cfgFile;
    DebuggerErrno ret = FileUtils::OpenFile(cfgFilePath_, cfgFile);
    if (ret != DebuggerErrno::OK) {
        LOG_ERROR(ret, "Failed to open file " + cfgFilePath_ + ".");
        return;
    }

    nlohmann::json content;
    nlohmann::json::const_iterator iter;
    try {
        cfgFile >> content;
    } catch (const nlohmann::json::parse_error& e) {
        LOG_ERROR(DebuggerErrno::ERROR_INVALID_FORMAT, "Failed to parse json file " + cfgFilePath_ + ".");
        return;
    }

    commonCfg.Parse(content);
    if (ELE_IN_VECTOR(commonCfg.tasks, DebuggerTaskType::TASK_FREE_BENCHMARK)) {
        iter = content.find(kTaskFreeBenchmark);
        if (iter != content.end()) {
            freeBenchmarkCfg = std::make_shared<FreeBenchmarkCfg>();
            freeBenchmarkCfg->Parse(*iter);
        }
    }

    bool isKernelDump = commonCfg.level == DebuggerLevel::L2;
    if (ELE_IN_VECTOR(commonCfg.tasks, DebuggerTaskType::TASK_DUMP_STATISTICS)) {
        iter = content.find(kTaskStatistics);
        if (iter != content.end()) {
            statisticCfg = std::make_shared<StatisticsCfg>();
            statisticCfg->isKernelDump = isKernelDump;
            statisticCfg->Parse(*iter);
        }
    }

    if (ELE_IN_VECTOR(commonCfg.tasks, DebuggerTaskType::TASK_DUMP_TENSOR)) {
        iter = content.find(kTaskDumpTensor);
        if (iter != content.end()) {
            dumpTensorCfg = std::make_shared<DumpTensorCfg>();
            dumpTensorCfg->isKernelDump = isKernelDump;
            dumpTensorCfg->Parse(*iter);
        }
    }

    if (ELE_IN_VECTOR(commonCfg.tasks, DebuggerTaskType::TASK_OVERFLOW_CHECK)) {
        iter = content.find(kTaskOverflowCheck);
        if (iter != content.end()) {
            overflowCheckCfg = std::make_shared<OverflowCheckCfg>();
            overflowCheckCfg->Parse(*iter);
        }
    }

    return;
}

int32_t DebuggerConfig::LoadConfig(const std::string& framework, const std::string& cfgFilePath)
{
    if (loaded) {
        LOG_WARNING(DebuggerErrno::ERROR, "Repeated initialization, which may lead to errors.");
        Reset();
    }

    cfgFilePath_ = FileUtils::GetAbsPath(cfgFilePath);
    if (cfgFilePath_ == "") {
        LOG_ERROR(DebuggerErrno::ERROR_CANNOT_PARSE_PATH, "Cannot parse path " + cfgFilePath + ".");
        return -1;
    }

    DebuggerErrno ret = FileUtils::CheckFileBeforeRead(cfgFilePath_, "r", FileType::JSON);
    if (ret != DebuggerErrno::OK) {
        LOG_ERROR(ret, "Config file " + cfgFilePath + " is invalid.");
        return -1;
    }

    int32_t enumId = GetEnumIdFromName(FrameworkEnum2Name, framework);
    if (enumId == debuggerInvalidEnum) {
        LOG_ERROR(DebuggerErrno::ERROR_UNKNOWN_VALUE, "Unknown framework " + framework +  ".");
        return -1;
    }
    framework_ = static_cast<DebuggerFramework>(enumId);

    Parse();
    if (ErrorInfosManager::GetTopErrLevelInDuration() >= DebuggerErrLevel::LEVEL_ERROR) {
        LOG_ERROR(DebuggerErrno::ERROR, "Failed to parse config file " + cfgFilePath + ".");
        return -1;
    }

    CheckConfigValidity();
    if (ErrorInfosManager::GetTopErrLevelInDuration() >= DebuggerErrLevel::LEVEL_ERROR) {
        LOG_ERROR(DebuggerErrno::ERROR, "Config file " + cfgFilePath + " is invalid.");
        return -1;
    }

    loaded = true;
    return 0;
}



bool DebuggerConfig::CheckConfigValidity()
{
    if (commonCfg.tasks.empty()) {
        LOG_WARNING(DebuggerErrno::ERROR, "No task configured. MsProbe will do nothing.");
        return true;
    }

    /* 解析时已做格式有效性校验，数值有效性放在python前端校验 */
    return true;
}

}