#include "utils.h"

#include <string.h>
#include <fcntl.h>
#include <libgen.h>
#include <limits.h>
#include <unistd.h>
#include <sys/stat.h>

int str_to_i64(const std::string& str, int64_t& num)
{
    if (str.empty()) {
        return -1;
    }
    size_t pos = 0;
    try {
        num = std::stoll(str, &pos);
    } catch (...) {
        return -1;
    }
    if (pos != str.size()) {
        return -1;
    }
    return 0;
}

bool PathUtils::IsFileExist(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return false;
    }
    return (access(path.c_str(), F_OK) == 0) ? true : false;
}

bool PathUtils::IsFileWritable(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return false;
    }
    return (access(path.c_str(), W_OK) == 0) ? true : false;
}

bool PathUtils::IsDir(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return false;
    }
    struct stat st{};
    int ret = lstat(path.c_str(), &st);
    if (ret != 0) {
        return false;
    }
    return S_ISDIR(st.st_mode) ? true : false;
}

bool PathUtils::CreateDir(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return false;
    }
    if (IsFileExist(path)) {
        return IsDir(path) ? true : false;
    }
    size_t pos = 0;
    while ((pos = path.find_first_of('/', pos)) != std::string::npos) {
        std::string base_dir = path.substr(0, ++pos);
        if (IsFileExist(base_dir)) {
            if (IsDir(base_dir)) {
                continue;
            } else {
                return false;
            }
        }
        if (mkdir(base_dir.c_str(), DATA_DIR_AUTHORITY) != 0) {
            return false;
        }
    }
    return (mkdir(path.c_str(), DATA_DIR_AUTHORITY) == 0) ? true : false;
}

std::string PathUtils::RealPath(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return "";
    }
    char realPath[PATH_MAX] = {0};
    if (realpath(path.c_str(), realPath) == nullptr) {
        return "";
    }
    return std::string(realPath);
}

std::string PathUtils::RelativeToAbsPath(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX) {
        return "";
    }
    if (path[0] != '/') {
        char pwd_path[PATH_MAX] = {0};
        if (getcwd(pwd_path, PATH_MAX) != nullptr) {
            return std::string(pwd_path) + "/" + path;
        }
        return "";
    }
    return std::string(path);
}

std::string PathUtils::DirName(const std::string &path)
{
    if (path.empty()) {
        return "";
    }
    char temp_path[PATH_MAX] = {0};
    strncpy(temp_path, path.c_str(), path.size() < PATH_MAX ? path.size() : PATH_MAX);
    char* path_c = dirname(temp_path);
    return path_c ? std::string(path_c) : "";
}

bool PathUtils::CreateFile(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX || !CreateDir(DirName(path))) {
        return false;
    }
    int fd = creat(path.c_str(), DATA_FILE_AUTHORITY);
    return (fd < 0 || close(fd) != 0) ? false : true;
}

bool PathUtils::IsSoftLink(const std::string &path)
{
    if (path.empty() || path.size() > PATH_MAX || !IsFileExist(path)) {
        return false;
    }
    struct stat st{};
    if (lstat(path.c_str(), &st) != 0) {
        return false;
    }
    return S_ISLNK(st.st_mode);
}

bool PathUtils::DirPathCheck(const std::string& abs_path)
{
    if (abs_path.empty() || abs_path.size() > PATH_MAX) {
        fprintf(stderr, "[ERROR] The length of Path %s is invalid.\n", abs_path.c_str());
        return false;
    }
    if (IsSoftLink(abs_path)) {
        fprintf(stderr, "[ERROR] Path %s is soft link.\n", abs_path.c_str());
        return false;
    }
    if (!IsFileExist(abs_path) && !CreateDir(abs_path)) {
        fprintf(stderr, "[ERROR] Path %s not exist and create failed.\n", abs_path.c_str());
        return false;
    }
    if (!IsDir(abs_path) || !IsFileWritable(abs_path)) {
        fprintf(stderr, "[ERROR] %s is not a directory or is not writable.\n", abs_path.c_str());
        return false;
    }
    return true;
}
