#ifndef METRIC_MARK_PROCESS_H
#define METRIC_MARK_PROCESS_H 

#include <vector>
#include "metric/MetricProcessBase.h"

namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

class KernelMetric {
    std::string name;
    std::string domain;
    double duration;
    double timestamp;
    uint32 deviceId;
public: 
    std::string seriesToJson();
}

class MetricKernelProcess: MetricProcessBase
{
private:
    std::vector<std::shared_ptr<msptiActivityMarker>> records;;
public:
    void ConsumeMsptiData(msptiActivity *record) override;
    void AggregatedData() override;
    void Clear() override;
};
}
}
}

#endif