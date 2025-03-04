#include "log.h"

void Log::PrintMsg(const std::string& msg, const std::string& level) const 
{
    std::ostringstream oss;
    oss << "\n" << level << getCurrentTimestamp() << " (PID:" << getpid() << ")";
    oss << msg << "\n"

    std::cout << oss.str();
}
