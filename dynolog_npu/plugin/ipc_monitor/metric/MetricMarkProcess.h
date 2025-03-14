#ifndef METRIC_MARK_PROCESS_H
#define METRIC_MARK_PROCESS_H 

#include <vector>
#include <memory>
#include "MetricProcessBase.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

struct MarkMetric {
    std::string name;
    std::string domain;
    uint64_t duration;
    uint64_t timestamp;
    uint32_t deviceId;
public:
    std::string seriesToJson();
};

struct RangeMarkData
{
    std::string name;
    std::string domain;
    uint64_t duration;
    uint64_t start{0};
    uint64_t end{0};
    uint64_t deviceStart{0};
    uint64_t deviceEnd{0};
    msptiActivitySourceKind sourceKind;
    uint32_t deviceId;
};


class MetricMarkProcess: public MetricProcessBase
{
public:
    MetricMarkProcess() = default;
    void ConsumeMsptiData(msptiActivity *record) override;
    std::vector<MarkMetric> AggregatedData();
    void SendProcessMessage() override;
    void Clear() override;
private:
    std::mutex dataMutex;
    std::vector<std::shared_ptr<msptiActivityMarker>> records;
};
}
}
}

#endif