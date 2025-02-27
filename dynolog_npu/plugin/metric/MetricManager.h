#include <vector>
#include <atomic>

#include "ipc_monitor/utils.h"
#include "ipc_monitor/singleton.h"
#include "ipc_monitor/mspti.h"

namespace dynolog_npu {
namespace metric {
class MetricManager: ipc_monitor::Singleton<MetricManager>
{
private:
    std::vector<std::atomic<bool>> kindSwitchs_;
    std::vector<std::atomic<bool>> consumeStatus_;
    std::atomic<uint32_t> ReportInterval_;
    std::vector<std::shared_ptr<MetricProcessBase>> metrics;
public:
    MetricManager(/* args */) = default;
    ~MetricManager() = default;
    ErrCode consumeMsptiData(msptiActivity *record);
    void setReportInterval(uint32_t intervalTimes);
    void sendMetricMsg();
};
}
}