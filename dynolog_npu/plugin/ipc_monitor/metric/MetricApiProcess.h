#ifndef METRIC_API_PROCESS_H
#define METRIC_API_PROCESS_H 

#include <vector>
#include <memory>
#include "metric/MetricProcessBase.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

struct ApiMetric {
    std::string kindName;
    double duration;
    uint32_t timestamp;
    uint32_t deviceId;
public:
    std::string seriesToJson();
};

class MetricApiProcess: public MetricProcessBase
{
private:
    std::vector<std::shared_ptr<msptiActivityApi>> records;
public:
    void ConsumeMsptiData(msptiActivity *record) override;
    std::string AggregatedData() override;
    void Clear() override;
};
}
}
}

#endif