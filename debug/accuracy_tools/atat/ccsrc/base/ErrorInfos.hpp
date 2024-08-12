#pragma once

#include <string>
#include <vector>
#include <tuple>
#include <mutex>
#include "include/ErrorCode.hpp"

namespace MindStudioDebugger
{

enum class DebuggerErrLevel {
    LEVEL_NONE,           /* 无 */ 
    LEVEL_DEBUG,          /* 仅作为调试信息，不影响功能 */
    LEVEL_INFO,           /* 用户需要感知的信息，一般不影响功能 */
    LEVEL_WARNING,        /* 告警，影响功能，但基础功能还能用 */
    LEVEL_ERROR,          /* 功能发生错误，本模块无法继续执行 */
    LEVEL_CRITICAL,       /* 系统级严重错误，需要立即强制停止程序执行 */
};

class ErrorInfosManager {
public:
    static void LogErrorInfo(DebuggerErrLevel level, DebuggerErrno errId, std::string info);
    static DebuggerErrLevel GetTopErrLevelInDuration();

private:
    static DebuggerErrLevel topLevel;
    static std::mutex mtx;
};

}