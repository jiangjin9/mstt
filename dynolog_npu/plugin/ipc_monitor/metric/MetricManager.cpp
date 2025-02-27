#include "metric/MetricManager.h"
#include "MetricKernelProcess.h"
#include "MetricMarkProcess.h"
#include "MetricAPIProcess.h"

namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

MetricManager::MetricManager(): TimerTask("MetricManager", 60),
kindSwitchs_(MSPTI_ACTIVITY_KIND_COUNT), consumeStatus_(MSPTI_ACTIVITY_KIND_COUNT), metrics(MSPTI_ACTIVITY_KIND_COUNT) {
    metrics[MSPTI_ACTIVITY_KIND_KERNEL] = std::make_shared<MetricKernelProcess>();
    metrics[MSPTI_ACTIVITY_KIND_API] = std::make_shared<MetricApiProcess>();
    metrics[MSPTI_ACTIVITY_KIND_MARKER] = std::make_shared<MetricMarkerProcess>();
}

ErrCode MetricManager::ConsumeMsptiData(msptiActivity *record) 
{
    if (!kindSwitchs_[record->kind]) {
        return ErrCode::PERMISSION;
    }
    auto metricProcess = metrics[record->kind];
    consumeStatus_[record->kind] = true;
    metricProcess->consumeMsptiData();
    consumeStatus_[record->kind] = false;
    return ErrCode::SUC;
}

void MetricManager::SetReportInterval(uint32_t intervalTimes)
{
    if (ReportInterval_.load() != intervalTimes) {
        // 这里需要添加一次发送请求
        SendMetricMsg();
        SetInterval(intervalTimes);
        ReportInterval_.store(intervalTimes);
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
            metrics[i]->SendMessage(metrics[i]->AggregatedData());
            metrics[i]->Clear();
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