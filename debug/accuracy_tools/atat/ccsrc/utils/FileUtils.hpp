#pragma once

#include <ios>
#include <string>
#include <fstream>
#include <iostream>
#include <nlohmann/json.hpp>

#include "include/ErrorCode.hpp"

namespace MindStudioDebugger {

constexpr uint32_t MAX_PKL_SIZE = 1024 * 1024 * 1024;
constexpr uint32_t MAX_NUMPY_SIZE = 10 * 1024 * 1024 * 1024;
constexpr uint32_t MAX_JSON_SIZE = 1024 * 1024 * 1024;
constexpr uint32_t MAX_PT_SIZE = 10 * 1024 * 1024 * 1024;
constexpr uint32_t MAX_CSV_SIZE = 1024 * 1024 * 1024;
constexpr uint32_t MAX_YAML_SIZE = 10 * 1024 * 1024;
constexpr uint32_t MAX_FILE_SIZE_DEFAULT = 10 * 1024 * 1024 * 1024;
constexpr mode_t NORMAL_FILE_MODE_DEFAULT = 0640;
constexpr mode_t READONLY_FILE_MODE_DEFAULT = 0440;
constexpr mode_t SCRIPT_FILE_MODE_DEFAULT = 0550;
constexpr mode_t NORMAL_DIR_MODE_DEFAULT = 0750;

enum class FileType {
    PKL,
    NUMPY,
    JSON,
    PT,
    CSV,
    YAML,

    /* Add new type before this line. */
    COMMON
};

namespace  FileUtils {

/* 基础检查函数库，不做过多校验，路径有效性由调用者保证 */
inline bool IsPathExist(const std::string& path);
inline std::string GetAbsPath(const std::string &path);
inline bool IsDir(const std::string& path);
inline bool IsRegularFile(const std::string& path);
inline bool IsFileSymbolLink(const std::string& path);
inline bool IsPathCharactersValid(const std::string& path);
inline bool IsFileReadable(const std::string& path);
inline bool IsFilWriteable(const std::string& path);
inline bool IsFilExcutable(const std::string& path);
inline bool IsDirReadable(const std::string& path);
inline std::string GetParentDir(const std::string& path);
inline std::string GetFileName(const std::string& path);
inline std::string GetFileSuffix(const std::string& path);
bool CheckFileRWX(const std::string& path, const std::string& permissions);
bool IsPathLengthLegal(const std::string& path);
inline bool IsPathDepthValid(const std::string& path);
bool IsFileOwner(const std::string& path);

/* 文件操作函数库，会对入参做基本检查 */
DebuggerErrno DeleteFile(const std::string &path);
DebuggerErrno DeleteDir(const std::string &path, bool recursion=false);
DebuggerErrno CreateDir(const std::string &path, bool recursion=false, mode_t mode=NORMAL_DIR_MODE_DEFAULT);
DebuggerErrno Chmod(const std::string& path, const mode_t& mode);
DebuggerErrno GetFileSize(const std::string &path, size_t& size);
DebuggerErrno OpenFile(const std::string& path, std::ifstream& ifs, std::ios::openmode mode=std::ios::in);
DebuggerErrno OpenFile(const std::string& path, std::ofstream& ofs, std::ios::openmode mode=std::ios::out);
DebuggerErrno DumpJson(const std::string &path, const nlohmann::json& content);

/* 通用检查函数 */
DebuggerErrno CheckDirCommon(const std::string &path);
DebuggerErrno CheckExistFile(const std::string &path, const std::string authority="r", FileType type=FileType::COMMON);
DebuggerErrno CheckFileBeforeCreateOrWrite(const std::string &path, bool overwrite=false);

}
}