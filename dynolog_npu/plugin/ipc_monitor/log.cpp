#include "log.h"
#include <iostream>
#include <sstream>

void Log::PrintMsg(const std::string& msg, const std::string& level) const 
{
    std::ostringstream oss;
    oss << msg << "\n";
    std::cout << oss.str();
}