#ifndef METRIC_KERNEL_PROCESS_H
#define METRIC_KERNEL_PROCESS_H 

#include <vector>
#include "metric/MetricProcessBase.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

class KernelMetric {
    std::string name;
    double duration;
    double timestamp;
    uint32_t deviceId;
public: 
    std::string seriesToJson();
};

class MetricKernelProcess: public MetricProcessBase
{
private:
    std::vector<std::shared_ptr<msptiActivityKernel>> records;
public:
    void ConsumeMsptiData(msptiActivity *record) override;
    std::string AggregatedData() override;
    void Clear() override;
};
}
}
}

#endif