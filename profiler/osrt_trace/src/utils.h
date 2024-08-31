#pragma once

#include <stdint.h>
#include <time.h>
#include <string>

#define LIKELY(x) (__builtin_expect(!!(x), 1))
#define UNLIKELY(x) (__builtin_expect(!!(x), 0))

const mode_t DATA_FILE_AUTHORITY = 0640;
const mode_t DATA_DIR_AUTHORITY = 0750;

inline uint64_t nsec_now()
{
    static const uint64_t S_TO_NS = 1000 * 1000 * 1000;
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return static_cast<uint64_t>(ts.tv_sec * S_TO_NS + ts.tv_nsec);
}

int str_to_u64(const std::string& str, uint64_t& num);


struct PathUtils {
    static bool IsFileExist(const std::string &path);
    static bool IsFileWritable(const std::string &path);
    static bool IsDir(const std::string &path);
    static bool CreateDir(const std::string &path);
    static std::string RealPath(const std::string &path);
    static std::string RelativeToAbsPath(const std::string &path);
    static std::string DirName(const std::string &path);
    static bool CreateFile(const std::string &path);
    static bool IsSoftLink(const std::string &path);
    static bool DirPathCheck(const std::string &path);
};
