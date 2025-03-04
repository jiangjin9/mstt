#include "DynoLogNpuMonitor.h"

#include <iostream>

#include "utils.h"
#include "InputParser.h"
#include "log.h"

namespace dynolog_npu {
namespace ipc_monitor {

bool DynoLogNpuMonitor::Init()
{
    if (isInitialized_) {
        std::cout << "[WRARNING] DynoLog npu monitor already initialized" << std::endl;
        return true;
    }
    bool res = ipcClient_.RegisterInstance(npuId_);
    if (res) {
        isInitialized_ = true;
        std::cout << "[INFO] DynoLog npu monitor initialized success !" << std::endl;
    }
    return res;
}

bool isMonitor(const std::unordered_map<std::string, std::string>& res) 
{   
    return true;
}

bool DynoLogNpuMonitor::DealMonitorReq(std::unordered_map<std::string, std::string>& cmd) 
{
    std::string enableActivity = cmd["MSPTI_ACTIVITY_KIND"];
    uint32_t reportTimes = 0;
    Str2Uint32(reportTimes, cmd["REPORT_INTERVAL_S"]);
    bool startSwitch = false;
    Str2Bool(startSwitch, cmd["NPU_MONITOR_START"]);
    bool endSwitch = false;
    Str2Bool(endSwitch, cmd["NPU_MONITOR_START"]);
    if (startSwitch) {
        PRINT_INFO("Start Mspti Monitor thread to collect, reportTimes: %s, enableActivity: %s", reportTimes, enableActivity);
    }

    if (endSwitch) {
        PRINT_INFO("End Mpsit Monitor thread");
    }
    return true;
}

std::string DynoLogNpuMonitor::Poll()
{
    std::string res = ipcClient_.IpcClientNpuConfig();
    auto cmd = dynolog_npu::profiler::InputParser::GetInstance()->DynoLogGetOpts(res);
    // 是个monitor的指令
    if (isMonitor(cmd)) {
        DealMonitorReq(cmd);
        return "";
    }
    if (res.empty()) {
        std::cout << "[INFO] Request for dynolog server is empty !" << std::endl;
        return "";
    }
    std::cout << "[INFO] Received NPU configuration successfully" << std::endl;
    return res;
}

} // namespace ipc_monitor
} // namespace dynolog_npu
