#include "MetricKernelProcess.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

void MetricKernelProcess::ConsumeMsptiData(msptiActivity *record) 
{
    msptiActivityKernel* kernel = ReinterpretConvert<msptiActivityKernel*>(record);
    msptiActivityKernel* ptr = ReinterpretConvert<msptiActivityKernel*>(MsptiMalloc(sizeof(msptiActivityKernel), 8));
    memcpy(ptr, kernel, sizeof(msptiActivityKernel));
    records.emplace_back(ptr);
}

std::string MetricKernelProcess::AggregatedData()
{
    auto deviceId2KernelData = groupby(records, [](std::shared_ptr<msptiActivityKernel> kernel) {
        return kernel->ds.deviceId;
    });
    for (auto& pair : deviceId2KernelData) {
        auto deviceId = pair->first;
        auto kernelData = pair->second;
        KernelMetric kernelMetric{};
        auto ans = std::accumulate(kernelData.begin(), kernelData.end(), 0,
                [](int acc, std::shared_ptr<msptiActivityKernel> kernel) {
                    return acc + kernel->end - kernel->start;
                });
        kernelMetric.duration = ans;
        kernelMetric.name = "msptiActivityKernel";
        kernelMetric.deviceId = deviceId;
        kernelMetric.timestamp = getCurrentTimestamp();
    }
    return kernelMetric.seriesToJson();
}

void MetricKernelProcess::Clear()
{
    records.clear();
}
}
}
}