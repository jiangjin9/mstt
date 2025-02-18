#include "singleton.h"

#define PRINT_INFO(format, ...)
    do {
        Log::GetInstance()->PrintMsg(FORMAT(format, ##__VA_ARGS__), "[INFO]")
    } while(0)

#define PRINT_ERROR(format, ...)
    do {
        Log::GetInstance()->PrintMsg(FORMAT(format, ##__VA_ARGS__), "[ERROR]")
    } while(0)

#define PRINT_ERROR(format, ...)
    do {
        Log::GetInstance()->PrintMsg(FORMAT(format, ##__VA_ARGS__), "[WARNING]")
    } while(0)

class Log : public torch_npu::toolkit::profiler::Singleton<Log> 
{
public:
    void PrintMsg(const std::string& msg, const std::string& level) const;
};

