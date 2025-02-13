#pragma once
#include "MonitorBase.h"
#include "DynoLogNpuMonitor.h"
#include <iostream>
#include <memory>

namespace torch_npu {
namespace profiler {

class PyDynamicMonitorProxy {
public:
    PyDynamicMonitorProxy() = default;
    bool InitDyno(int npuId)
    {
         try {
             monitor_ = DynoLogNpuMonitor::GetInstance();
             monitor_->SetNpuId(npuId);
             bool res = monitor_->Init();
             return res;
         } catch (const std::exception &e) {
             std::cout << "[ERROR] Error when init dyno " << e.what() << std::endl;
             return false;
         }
    }

    std::string PollDyno()
    {
         return monitor_->Poll();
    };

private:
    MonitorBase *monitor_ = nullptr;
};

} // namespace profiler
} // namespace torch_npu
