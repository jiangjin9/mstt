#ifndef METRIC_MEMCPY_PROCESS_H
#define METRIC_MEMCPY_PROCESS_H 

#include <vector>
#include "metric/MetricProcessBase.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

struct MemCpyMetric {
    std::string name;
    double duration;
    uint64_t timestamp;
    uint32_t deviceId;
public: 
    std::string seriesToJson();
};

class MetricMemCpyProcess: public MetricProcessBase
{
private:
    std::mutex dataMutex;
    std::vector<std::shared_ptr<msptiActivityKernel>> records;
public:
    MetricKernelProcess() = default;
    void ConsumeMsptiData(msptiActivity *record) override;
    std::vector<MemCpyMetric> AggregatedData() override;
    void SendProcessMessage() override;
    void Clear() override;
};
}
}
}

#endif