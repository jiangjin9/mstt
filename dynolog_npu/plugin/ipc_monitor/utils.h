#ifndef IPC_MONITOR_UTILS_H
#define IPC_MONITOR_UTILS_H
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
#include <iostream>
#include <unordered_map>


namespace dynolog_npu {
namespace ipc_monitor {
constexpr int MaxParentPids = 5;
int32_t GetProcessId();
std::string GenerateUuidV4();
std::vector<int32_t> GetPids();
std::pair<int32_t, std::string> GetParentPidAndCommand(int32_t pid);
std::vector<std::pair<int32_t, std::string>> GetPidCommandPairsofAncestors();
std::string getCurrentTimestamp();
bool Str2Uint32(uint32_t& dest, const std::string& str);
bool Str2Bool(bool& dest, const std::string& str);
std::string& trim(std::string& str);
std::vector<std::string> split(const std::string& str, char delimiter);

enum class SubModule {
    IPC = 0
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
};


std::string formatErrorCode(SubModule submodule, ErrCode errorCode);

#define IPC_ERROR(error) formatErrorCode(SubModule::IPC, error)

template<typename T, typename V>
inline T ReinterpretConvert(V ptr) {
    return reinterpret_cast<T>(ptr);
}

template <typename T, typename KeyType, typename KeyFunc>
std::unordered_map<KeyType, std::vector<T>> groupby(const std::vector<T>& vec, KeyFunc keyFunc) {
    std::unordered_map<KeyType, std::vector<T>> grouped;
    for (const auto& item : vec) {
        grouped[keyFunc(item)].push_back(item);
    }
    return grouped;
}

template <typename Container, typename Predicate>
auto filter(const Container& container, Predicate predicate) {
    Container result;
    result.reserve(container.size());
    for (const auto& item : container) {
        if (predicate(item)) {
            result.push_back(item);
        }
    }
    return result;
}
} // namespace ipc_monitor
} // namespace dynolog_npu

#endif
