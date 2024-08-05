#include <string>
#include <filesystem>
#include <regex>
#include <string>
#include <map>
#include <errno.h>
#include <sys/stat.h>
#include <unistd.h>
#include <sys/types.h> 

#include "include/ErrorCode.hpp"
#include "FileUtils.hpp"

namespace MindStudioDebugger {
namespace  FileUtils {

using namespace  MindStudioDebugger;

constexpr char separator = '/';
constexpr uint32_t FULL_PATH_LENGTH_MAX = 4096;
constexpr uint32_t FILE_NAME_LENGTH_MAX = 255;
constexpr uint32_t PATH_DEPTH_MAX = 32;
constexpr char* FILE_VALID_PATTERN = "^[a-zA-Z0-9_.:/-]+$";

/* 基础检查函数库，不做过多校验，路径有效性由调用者保证 */
inline bool IsPathExist(const std::string& path)
{
    return std::filesystem::exists(path);
}

inline std::string GetAbsPath(const std::string &path)
{
    return std::move(std::filesystem::absolute(path).string());
}

inline bool IsDir(const std::string& path)
{
    return std::filesystem::is_directory(path);
}

inline bool IsRegularFile(const std::string& path)
{
    return std::filesystem::is_regular_file(path);
}

inline bool IsFileSymbolLink(const std::string& path)
{
    return std::filesystem::is_symlink(path);
}

inline bool IsPathCharactersValid(const std::string& path)
{
    return std::regex_match(path, std::regex(FILE_VALID_PATTERN));
}

inline bool IsFileReadable(const std::string& path)
{
    return access(path.c_str(), R_OK) == 0;
}

inline bool IsFilWriteable(const std::string& path)
{
    return access(path.c_str(), W_OK) == 0;
}

inline bool IsFilExcutable(const std::string& path)
{
    return (access(path.c_str(), R_OK) == 0) && (access(path.c_str(), X_OK) == 0);
}

inline bool IsDirReadable(const std::string& path)
{
    return (access(path.c_str(), R_OK) == 0) && (access(path.c_str(), X_OK) == 0);
}

inline std::string GetParentDir(const std::string& path)
{
    return std::move(std::filesystem::path(path).parent_path().string());
}

inline std::string GetFileName(const std::string& path)
{
    return std::move(std::filesystem::path(path).filename().string());
}

inline std::string GetFileSuffix(const std::string& path)
{
    return std::move(std::filesystem::path(path).extension().string());
}

bool CheckFileRWX(const std::string& path, const std::string& permissions)
{
    if (permissions.find('r') != std::string::npos && !IsFileReadable(path)) {
        return false;
    }
    if (permissions.find('w') != std::string::npos && !IsFilWriteable(path)) {
        return false;
    }
    if (permissions.find('x') != std::string::npos && !IsFilExcutable(path)) {
        return false;
    }
    return true;
}

bool IsPathLengthLegal(const std::string& path)
{
    if (path.length() > FULL_PATH_LENGTH_MAX || path.length() == 0) {
        return false;
    }
    size_t pos = path.find_last_of(separator);
    if (pos == std::string::npos) {
        pos = 0;
    }
    if (path.length() - pos > FILE_NAME_LENGTH_MAX) {
        return false;
    }
    return true;
}

inline bool IsPathDepthValid(const std::string& path)
{
    return std::count(path.begin(), path.end(), separator) <= PATH_DEPTH_MAX;
}

bool IsFileOwner(const std::string& path)
{
    struct stat file_stat;
    if (stat(path.c_str(), &file_stat) == 0) {
        if (file_stat.st_uid == getuid()) {
            return true;
        }
    }
    return false;
}

/* 文件操作函数库，会对入参做基本检查 */
DebuggerErrno DeleteFile(const std::string &path)
{
    if (!IsPathExist(path)) {
        return DebuggerErrno::OK;
    }
    if (IsFileSymbolLink(path)) {
        return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
    }

    try {
        return std::filesystem::remove(path) ? DebuggerErrno::OK : DebuggerErrno::ERROR_SYSCALL_FAILED;
    } catch (const std::filesystem::filesystem_error& e) {
        return DebuggerErrno::ERROR_SYSCALL_FAILED;
    }
}

DebuggerErrno DeleteDir(const std::string &path, bool recursion=false)
{
    if (!IsPathExist(path)) {
        return DebuggerErrno::OK;
    }
    if (IsFileSymbolLink(path)) {
        return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
    }
    try {
        if (recursion) {
            return std::filesystem::remove_all(path) > 0 ? DebuggerErrno::OK : DebuggerErrno::ERROR_SYSCALL_FAILED;
        } else {
            return std::filesystem::remove(path) ? DebuggerErrno::OK : DebuggerErrno::ERROR_SYSCALL_FAILED;
        }
    } catch (const std::filesystem::filesystem_error& e) {
        return DebuggerErrno::ERROR_SYSCALL_FAILED;
    }
}

static DebuggerErrno CreateDirAux(const std::filesystem::path& path, bool recursion, mode_t mode)
{
    std::filesystem::path parent = path.parent_path();
    DebuggerErrno ret;
    if (!std::filesystem::exists(parent)) {
        if (!recursion) {
            return DebuggerErrno::ERROR_DIR_NOT_EXISTS;
        }
        /* 前面有检查过路径深度，这里递归是安全的 */
        ret = CreateDirAux(parent, recursion, mode);
        if(ret != DebuggerErrno::OK) {
            return ret;
        }
    }
    if (mkdir(path.string().c_str(), mode) != 0) {
        if (errno == EACCES || errno == EROFS) {
            return DebuggerErrno::ERROR_PERMISSION_DENINED;
        } else{
            return DebuggerErrno::ERROR_SYSCALL_FAILED;
        }
    }
    return DebuggerErrno::OK;
}

DebuggerErrno CreateDir(const std::string &path, bool recursion=false, mode_t mode=NORMAL_DIR_MODE_DEFAULT)
{
    if (IsPathExist(path)) {
        return DebuggerErrno::OK;
    }

    std::string realPath = GetAbsPath(path);
    if (!IsPathLengthLegal(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_LOOG;
    }
    if (!IsPathCharactersValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_CONTAINS_INVALID_CHAR;
    }
    if (!IsPathDepthValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_DEEP;
    }

    return CreateDirAux(path, recursion, mode);
}

DebuggerErrno Chmod(const std::string& path, const mode_t& mode)
{
    if (!IsPathExist(path)) {
        return DebuggerErrno::ERROR_FILE_NOT_EXISTS;
    }
    if (IsFileSymbolLink(path)) {
        return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
    }

    std::string absPath = GetAbsPath(path);
    return chmod(absPath.c_str(), mode) == 0 ? DebuggerErrno::OK : DebuggerErrno::ERROR_SYSCALL_FAILED;
}

DebuggerErrno GetFileSize(const std::string &path, size_t& size)
{
    if (!IsPathExist(path)) {
        return DebuggerErrno::ERROR_FILE_NOT_EXISTS;
    }
    if (!IsRegularFile(path)) {
        return DebuggerErrno::ERROR_ILLEGAL_FILE_TYPE;
    }
    
    size = static_cast<size_t>(std::filesystem::file_size(path));
    return DebuggerErrno::OK;
}

DebuggerErrno OpenFile(const std::string& path, std::ifstream& ifs, std::ios::openmode mode=std::ios::in)
{
    if (!IsPathExist(path)) {
        return DebuggerErrno::ERROR_FILE_NOT_EXISTS;
    }

    std::string realPath = GetAbsPath(path);
    DebuggerErrno ret = CheckExistFile(realPath);
    if (ret != DebuggerErrno::OK) {
        return ret;
    }

    std::ifstream tmpifs(realPath, mode);
    if (!tmpifs.is_open()) {
        return DebuggerErrno::ERROR_FAILED_TO_OPEN_FILE;
    }

    ifs = std::move(tmpifs);
    return DebuggerErrno::OK;
}

DebuggerErrno OpenFile(const std::string& path, std::ofstream& ofs, std::ios::openmode mode=std::ios::out)
{
    DebuggerErrno ret;
    std::string realPath = GetAbsPath(path);
    std::string parent = GetParentDir(realPath);

    ret = CheckFileBeforeCreateOrWrite(realPath, true);
    if (ret != DebuggerErrno::OK) {
        return ret;
    }

    if (!IsPathExist(parent)) {
        ret = CreateDir(parent, true);
        if (ret != DebuggerErrno::OK) {
            return ret;
        }
    }

    std::ofstream tmpofs(realPath, mode);
    if (!tmpofs.is_open()) {
        return DebuggerErrno::ERROR_FAILED_TO_OPEN_FILE;
    }

    ofs = std::move(tmpofs);
    return DebuggerErrno::OK;
}

DebuggerErrno DumpJson(const std::string &path, const nlohmann::json& content)
{
    DebuggerErrno ret;
    std::ofstream ofs;

    ret = OpenFile(path, ofs);
    if (ret != DebuggerErrno::OK) {
        return ret;
    }

    try {
        ofs << content.dump();
    } catch (std::exception &e) {
        ret = DebuggerErrno::ERROR_FAILED_TO_WRITE_FILE;
    }

    ofs.close();
    return ret;
}

/* 通用检查函数 */
DebuggerErrno CheckFileSuffixAndSize(const std::string &path, FileType type)
{
    static const std::map<FileType, std::pair<std::string, size_t>> FileTypeCheckTbl = {
        {FileType::PKL, {".kpl", MAX_PKL_SIZE}},
        {FileType::NUMPY, {".npy", MAX_NUMPY_SIZE}},
        {FileType::JSON, {".json", MAX_JSON_SIZE}},
        {FileType::PT, {".pt", MAX_PT_SIZE}},
        {FileType::CSV, {".csv", MAX_CSV_SIZE}},
        {FileType::YAML, {".yaml", MAX_YAML_SIZE}},
    };

    size_t size;
    if (GetFileSize(path, size) != DebuggerErrno::OK) {
        return DebuggerErrno::ERROR_ILLEGAL_FILE_TYPE;
    }

    if (type == FileType::COMMON) {
        if (size > MAX_FILE_SIZE_DEFAULT) {
            return DebuggerErrno::ERROR_FILE_TOO_LARGE;
        }
        return DebuggerErrno::OK;
    }

    auto iter = FileTypeCheckTbl.find(type);
    if (iter == FileTypeCheckTbl.end()) {
        return DebuggerErrno::ERROR_UNKNOWN_FILE_SUFFIX;
    }

    std::string suffix = std::filesystem::path(path).extension().string();
    if (suffix != iter->second.first) {
        return DebuggerErrno::ERROR_UNKNOWN_FILE_SUFFIX;
    }
    if (size > iter->second.second) {
        return DebuggerErrno::ERROR_FILE_TOO_LARGE;
    }

    return DebuggerErrno::OK;
}

DebuggerErrno CheckDirCommon(const std::string &path)
{
    std::string realPath = GetAbsPath(path);
    if (!IsPathExist(realPath)) {
        return DebuggerErrno::ERROR_FILE_NOT_EXISTS;
    }
    if (!IsPathLengthLegal(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_LOOG;
    }
    if (!IsPathCharactersValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_CONTAINS_INVALID_CHAR;
    }
    if (!IsPathDepthValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_DEEP;
    }
    if (IsFileSymbolLink(path)) {
        return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
    }
    if (IsDirReadable(path)) {
        return DebuggerErrno::ERROR_PERMISSION_DENINED;
    }

    return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
}

DebuggerErrno CheckExistFile(const std::string &path, const std::string authority="r", FileType type=FileType::COMMON)
{
    std::string realPath = GetAbsPath(path);
    if (!IsPathExist(realPath)) {
        return DebuggerErrno::ERROR_FILE_NOT_EXISTS;
    }
    if (!IsPathLengthLegal(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_LOOG;
    }
    if (!IsPathCharactersValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_CONTAINS_INVALID_CHAR;
    }
    if (!IsPathDepthValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_DEEP;
    }
    if (IsFileSymbolLink(realPath)) {
        return DebuggerErrno::ERROR_NOT_ALLOW_SOFTLINK;
    }
    if (!CheckFileRWX(realPath, authority)) {
        return DebuggerErrno::ERROR_PERMISSION_DENINED;
    }

    /* 如果是/dev/random之类的无法计算size的文件，不要用本函数check */
    return CheckFileSuffixAndSize(path, type);
}

DebuggerErrno CheckFileBeforeCreateOrWrite(const std::string &path, bool overwrite=false)
{
    std::string realPath = GetAbsPath(path);
    if (!IsPathLengthLegal(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_LOOG;
    }
    if (!IsPathCharactersValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_CONTAINS_INVALID_CHAR;
    }
    if (!IsPathDepthValid(realPath)) {
        return DebuggerErrno::ERROR_PATH_TOO_DEEP;
    }
    if (IsPathExist(realPath)) {
        if (!overwrite) {
            return DebuggerErrno::ERROR_FILE_ALREADY_EXISTS;
        }
        /* 默认不允许覆盖其他用户创建的文件，若有特殊需求（如多用户通信管道等）由业务自行校验 */
        if (!IsFileOwner(realPath)) {
            return DebuggerErrno::ERROR_PERMISSION_DENINED;
        }
    }
    return DebuggerErrno::OK;
}

}
}