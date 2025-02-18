#pragma once
#include <sys/types.h>
#include <unistd.h>
#include <cstdint>
#include <vector>
#include <string>
#include <random>
#include <fstream>
#include <sstream>
#include <chrono>
#include <iomanip>
#include <unordered_map>


namespace torch_npu {
namespace profiler {

constexpr int MaxParentPids = 5;
int32_t GetProcessId();
std::string GenerateUuidV4();
std::vector<int32_t> GetPids();
std::pair<int32_t, std::string> GetParentPidAndCommand(int32_t pid);
std::vector<std::pair<int32_t, std::string>> GetPidCommandPairsofAncestors();
static std::string getCurrentTimestamp();

static std::uint32_t Str2Uint32(uint32_t& dest, const std::string& str);
static std::uint32_t Str2Bool(bool& dest, const std::string& str);

enum class SubModule {
    PTA = 0,
    OPS = 1,
    DIST = 2,
    GRAPH = 3,
    PROF = 4
};

enum class ErrCode {
    SUC = 0,
    PARAM = 1,
    TYPE = 2,
    VALUE = 3,
    PTR = 4,
    INTERNAL = 5,
    MEMORY = 6,
    NOT_SUPPORT = 7,
    NOT_FOUND = 8,
    UNAVAIL = 9,
    SYSCALL = 10,
    TIMEOUT = 11,
    PERMISSION = 12,
    ACL = 100,
    HCCL = 200,
    GE = 300
};


std::string formatErrorCode(SubModule submodule, ErrCode errorCode);

#define PROF_ERROR(error) formatErrorCode(SubModule::PROF, error)


} // namespace profiler
} // namespace torch_npu

