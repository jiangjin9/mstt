#pragma once
#include "singleton.h"

#define PRINT_INFO(format, ...)                                                 \
    do {                                                                        \
        Log::GetInstance()->PrintMsg(format, "[INFO]");   \
    } while(0)                                                                  \

#define PRINT_WARNING(format, ...)                                                 \
    do {                                                                        \
        Log::GetInstance()->PrintMsg(format, "[WARNING]");   \
    } while(0)                                                                  \

#define PRINT_ERROR(format, ...)                                                 \
    do {                                                                        \
        Log::GetInstance()->PrintMsg(format, "[ERROR]");   \
    } while(0)                                                                  \

class Log : public dynolog_npu::ipc_monitor::Singleton<Log>
{
public:
    void PrintMsg(const std::string& msg, const std::string& level) const;
};
