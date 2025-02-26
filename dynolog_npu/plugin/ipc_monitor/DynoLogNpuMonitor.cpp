#include "DynoLogNpuMonitor.h"

#include <iostream>

#include "utils.h"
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

ErrCode DynoLogNpuMonitor::DealMonitorReq(const MsptiMonitorCfg& cmd) 
{
    if (cmd.monitorStart && !msptiMonitor_.IsStarted()) {
        PRINT_INFO("Start Mspti Monitor thread to collect, reportTimes: %s, enableActivity: %s", reportTimes, enableActivity);
        msptiMonitor_.Start();
    }

    if (cmd.monitorStop && msptiMonitor_.IsStarted()) {
        PRINT_INFO("End Mpsit Monitor thread");
        msptiMonitor_.Stop();
    }

    for (auto activity : cmd.enableActivities) {
        if (activity > MSPTI_ACTIVITY_KIND_INVALID) {
            msptiMonitor_.EnableActivity(activity);
        }
    }
    msptiMonitor_.SetFlushInterval(cmd.reportIntervals);
    return ErrCode.SUC;
}

std::string DynoLogNpuMonitor::Poll()
{
    std::string res = ipcClient_.IpcClientNpuConfig();
    if (res.size() == 4) {  // res为4，表示dynolog注册进程成功
        PRINT_INFO("Regist dynolog success");
        return "";
    }
    if (res.empty()) {
        std::cout << "[INFO] Request for dynolog server is empty !" << std::endl;
        return "";
    }
    std::cout << "[INFO] Received NPU configuration successfully" << std::endl;
    return res;
}

void DynoLogNpuMonitor::EnableMsptiMonitor(std::unordered_map<std::string, std::string>& cfg_map) 
{
    auto cmd = InputParser::GetInstance()->DynoLogGetOpts(cfg_map);
    if (cmd.isMonitor) {
        auto ans = DealMonitorReq(cmd);
        if (ans != ErrCode.SUC) {
            PRINT_ERROR("deal monitor request fail, because" + IPC_ERROR(ans));
        }
    }
}

} // namespace ipc_monitor
} // namespace dynolog_npu