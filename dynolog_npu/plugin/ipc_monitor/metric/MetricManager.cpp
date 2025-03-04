#include "MetricManager.h"
#include "MetricKernelProcess.h"
#include "MetricApiProcess.h"
#include "MetricMemCpyProcess.h"

namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

constexpr int DEFALUT_REPORT_INTERVAL = 60;

MetricManager::MetricManager(): TimerTask("MetricManager", DEFALUT_REPORT_INTERVAL),
kindSwitchs_(MSPTI_ACTIVITY_KIND_COUNT), consumeStatus_(MSPTI_ACTIVITY_KIND_COUNT){
    metrics.resize(MSPTI_ACTIVITY_KIND_COUNT);
    metrics[MSPTI_ACTIVITY_KIND_KERNEL] = std::make_shared<MetricKernelProcess>();
    metrics[MSPTI_ACTIVITY_KIND_API] = std::make_shared<MetricApiProcess>();
    metrics[MSPTI_ACTIVITY_KIND_MEMCPY] = std::make_shared<MetricMemCpyProcess>();
}

ErrCode MetricManager::ConsumeMsptiData(msptiActivity *record) 
{
    if (!kindSwitchs_[record->kind]) {
        return ErrCode::PERMISSION;
    }
    auto metricProcess = metrics[record->kind];
    consumeStatus_[record->kind] = true;
    metricProcess->ConsumeMsptiData(record);
    consumeStatus_[record->kind] = false;
    return ErrCode::SUC;
}

void MetricManager::SetReportInterval(uint32_t intervalTimes)
{
    if (reportInterval_.load() != intervalTimes) {
        SendMetricMsg();
        SetInterval(intervalTimes);
        reportInterval_.store(intervalTimes);
    }
}

void MetricManager::ExecuteTask()
{
    SendMetricMsg();
}

void MetricManager::SendMetricMsg()
{
    for (int i = 0; i < MSPTI_ACTIVITY_KIND_COUNT; i++) {
        if (kindSwitchs_[i].load()) {
            metrics[i]->SendProcessMessage();
        }
    }
}

void MetricManager::EnableKindSwitch_(msptiActivityKind kind) 
{
    kindSwitchs_[kind] = true;
}
}
}
}