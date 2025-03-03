#ifndef METRIC_API_PROCESS_H
#define METRIC_API_PROCESS_H 

#include <vector>
#include <memory>
#include "MetricProcessBase.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

struct ApiMetric {
    std::string kindName;
    double duration;
    uint64_t timestamp;
    uint32_t deviceId;
public:
    std::string seriesToJson();
};

class MetricApiProcess: public MetricProcessBase
{
private:
    std::mutex dataMutex;
    std::vector<std::shared_ptr<msptiActivityApi>> records;
public:
    MetricApiProcess() = default;
    void ConsumeMsptiData(msptiActivity *record) override;
    std::vector<ApiMetric> AggregatedData() override;
    void SendprocessMessage() override;
    void Clear() override;
};
}
}
}

#endif