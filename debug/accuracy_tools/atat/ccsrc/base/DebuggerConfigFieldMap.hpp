#pragma once

#include <string>
#include <map>

#include "DebuggerConfig.hpp"

namespace MindStudioDebugger {

constexpr char *kTaskFreeBenchmark = "free_benchmark";
constexpr char *kTaskStatistics = "statistics";
constexpr char *kTaskDumpTensor = "tensor";
constexpr char *kTaskOverflowCheck = "overflow_check";

constexpr char *kDeviceNPU = "npu";
constexpr char *kDeviceGPU = "gpu";
constexpr char *kDeviceCPU = "cpu";

constexpr char *kLevel0 = "L0";
constexpr char *kLevel1 = "L1";
constexpr char *kLevel2 = "L2";
constexpr char *kLevelMix = "mix";

constexpr char *kDirectionForward = "forward";
constexpr char *kDirectionBackward = "backward";
constexpr char *kDirectionBoth = "both";
constexpr char *kInOutInput = "input";
constexpr char *kInOutOutput = "output";
constexpr char *kInOutBoth = "both";
constexpr char *kDataModeAll = "all";

constexpr char *kPertModeImprovePrecision = "improve_precision";
constexpr char *kPertModeAddNoise = "add_noise";
constexpr char *kPertModeNoChange = "no_change";
constexpr char *kPertModeBitNoise = "bit_noise";
constexpr char *kPertModeChangeValue = "change_value";
constexpr char *kPertModeToCpu = "to_cpu";

constexpr char *kFreeBenchmarkHandlerCheck = "check";
constexpr char *kFreeBenchmarkHandlerFix = "fix";

constexpr char *kDumpFileFormatBin = "bin";
constexpr char *kDumpFileFormatNpy = "npy";

constexpr char *kOpCheckLevelAiCore = "aicore";
constexpr char *kOpCheckLevelAtomic = "atomic";
constexpr char *kOpCheckLevelAll = "all";

constexpr char *kTasks = "tasks";
constexpr char *kOutputPath = "dump_path";
constexpr char *kRank = "rank";
constexpr char *kStep = "step";
constexpr char *kLevel = "level";
constexpr char *kSeed = "seed";
constexpr char *kIsDeterministic = "is_deterministic";
constexpr char *kEnableDataloader = "enable_dataloader";

constexpr char *kScope = "scope";
constexpr char *kList = "list";
constexpr char *kFuzzDevice = "fuzz_device";
constexpr char *kPretMode = "pret_mode";
constexpr char *kHandlerType = "handler_type";
constexpr char *kFuzzLevel = "fuzz_level";
constexpr char *kFuzzStage = "fuzz_stage";
constexpr char *kIfPreheat = "if_preheat";
constexpr char *kPreheatStep = "preheat_step";
constexpr char *kMaxSample = "max_sample";

constexpr char *kDataMode = "data_mode";
constexpr char *kSummaryMode = "summary_mode";
constexpr char *kFileFormat = "file_format";
constexpr char *kOverflowNums = "overflow_nums";
constexpr char *kCheckMode = "check_mode";

constexpr char *kStatistics = "statistics";
constexpr char *kMd5 = "md5";
constexpr char *kMax = "max";
constexpr char *kMin = "min";
constexpr char *kL2Norm = "l2norm";

static const std::map<int32_t, std::string> TaskTypeEnum2Name = {
    {static_cast<int32_t>(DebuggerTaskType::TASK_DUMP_TENSOR), kTaskDumpTensor},
    {static_cast<int32_t>(DebuggerTaskType::TASK_DUMP_STATISTICS), kTaskStatistics},
    {static_cast<int32_t>(DebuggerTaskType::TASK_OVERFLOW_CHECK), kTaskOverflowCheck},
    {static_cast<int32_t>(DebuggerTaskType::TASK_FREE_BENCHMARK), kTaskFreeBenchmark},
};

static const std::map<int32_t, std::string> DeviceTypeEnum2Name = {
    {static_cast<int32_t>(DebuggerDevType::DEVICE_TYPE_NPU), kDeviceNPU},
    {static_cast<int32_t>(DebuggerDevType::DEVICE_TYPE_GPU), kDeviceGPU},
    {static_cast<int32_t>(DebuggerDevType::DEVICE_TYPE_CPU), kDeviceCPU},
};

static const std::map<int32_t, std::string> DebuggerLevelEnum2Name = {
    {static_cast<int32_t>(DebuggerLevel::L0), kLevel0},
    {static_cast<int32_t>(DebuggerLevel::L1), kLevel1},
    {static_cast<int32_t>(DebuggerLevel::L2), kLevel2},
    {static_cast<int32_t>(DebuggerLevel::MIX), kLevelMix},
};

static const std::map<int32_t, std::string> DataDirectionEnum2Name = {
    {static_cast<int32_t>(DebuggerDataDirection::DIRECTION_FORWARD), kDirectionForward},
    {static_cast<int32_t>(DebuggerDataDirection::DIRECTION_BACKWARD), kDirectionBackward},
    {static_cast<int32_t>(DebuggerDataDirection::DIRECTION_BOTH), kDirectionBoth},
};

static const std::map<int32_t, std::string> DataInOutEnum2Name = {
    {static_cast<int32_t>(DebuggerDataInOut::INOUT_INPUT), kInOutInput},
    {static_cast<int32_t>(DebuggerDataInOut::INOUT_OUTPUT), kInOutOutput},
    {static_cast<int32_t>(DebuggerDataInOut::INOUT_BOTH), kInOutBoth},
};

static const std::map<int32_t, std::string> PertModeEnum2Name = {
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_IMPROVE_PRECISION), kPertModeImprovePrecision},
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_ADD_NOISE), kPertModeAddNoise},
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_NO_CHANGE), kPertModeNoChange},
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_BIT_NOISE), kPertModeBitNoise},
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_CHANGE_VALUE), kPertModeChangeValue},
    {static_cast<int32_t>(DebuggerPertMode::PERT_MODE_TO_CPU), kPertModeToCpu},
};

static const std::map<int32_t, std::string> FreeBenchmarkHandlerTypeEnum2Name = {
    {static_cast<int32_t>(FreeBenchmarkHandlerType::HANDER_TYPE_CHECK), kFreeBenchmarkHandlerCheck},
    {static_cast<int32_t>(FreeBenchmarkHandlerType::HANDER_TYPE_FIX), kFreeBenchmarkHandlerFix},
};

static const std::map<int32_t, std::string> DumpFileFormatEnum2Name = {
    {static_cast<int32_t>(DebuggerDumpFileFormat::FILE_FORMAT_BIN), kDumpFileFormatBin},
    {static_cast<int32_t>(DebuggerDumpFileFormat::FILE_FORMAT_NPY), kDumpFileFormatNpy},
};

static const std::map<int32_t, std::string> OpCheckLevelEnum2Name = {
    {static_cast<int32_t>(DebuggerOpCheckLevel::CHECK_LEVEL_AICORE), kOpCheckLevelAiCore},
    {static_cast<int32_t>(DebuggerOpCheckLevel::CHECK_LEVEL_ATOMIC), kOpCheckLevelAtomic},
    {static_cast<int32_t>(DebuggerOpCheckLevel::CHECK_LEVEL_ALL), kOpCheckLevelAll},
};

static const std::map<int32_t, std::string> SummaryOptionEnum2Name = {
    {static_cast<int32_t>(DebuggerSummaryOption::MAX), kMax},
    {static_cast<int32_t>(DebuggerSummaryOption::MIN), kMin},
    {static_cast<int32_t>(DebuggerSummaryOption::L2NORM), kL2Norm},
    {static_cast<int32_t>(DebuggerSummaryOption::MD5), kMd5},
};

}