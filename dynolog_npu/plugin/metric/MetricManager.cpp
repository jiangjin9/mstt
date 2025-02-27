#include "MetricManager.cpp"

namespace dynolog_npu {
namespace metric {


ErrCode MetricManager::consumeMsptiData(msptiActivity *record) 
{
    if (!kindSwitch[record-kind]) {
        return ErrCode.PERMISSION;
    }
    metricProcessBase metricProcess = metrics[record->kind];
    consumeStatus_[record->kind] = true;
    metricProcess.consumeMsptiData();
    consumeStatus_[record->kind] = false;
    return ErrCode.PERMISSION;
}

void MetricManager::setReportInterval(uint32_t intervalTimes)
{
    ReportInterval_.store(intervalTimes);
}

void MetricManager::Run()
{
    while (true)
    {   
        std::unique_lock<std::mutex> lock(cvMtx_);
        cv_.wait_for(lock, std::chrono::seconds(flushInterval_.load()),
                         [&]() { return checkFlush_.load() || !start_.load();});
        sendMetricMsg();
    }
}

void sendMetricMsg()
{
    for (int i = 0; i < MSPTI_ACTIVITY_KIND_COUNT; i++) {
        if (kindSwitchs[i]) {
            metric_process.sendMessage();
        }
    }
}
}
}