#include <utility>
#include "ErrorInfos.hpp"

namespace MindStudioDebugger {

std::mutex ErrorInfosManager::mtx;
DebuggerErrLevel ErrorInfosManager::topLevel = DebuggerErrLevel::LEVEL_NONE;

void ErrorInfosManager::LogErrorInfo(DebuggerErrLevel level, DebuggerErrno errId, std::string info)
{
    std::lock_guard<std::mutex> lk(mtx);
    /* TODO */
    return;
}

DebuggerErrLevel ErrorInfosManager::GetTopErrLevelInDuration()
{
    std::lock_guard<std::mutex> lk(mtx);
    DebuggerErrLevel ret = topLevel;
    topLevel = DebuggerErrLevel::LEVEL_NONE;
    return ret;
}

}