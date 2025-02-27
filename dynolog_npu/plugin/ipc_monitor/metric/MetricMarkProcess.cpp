#include "metric/MetricProcessBase.h"

namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

void MetricMarkerProcess::ConsumeMsptiData(msptiActivity *record) 
{
    msptiActivityMarker* marker = ReinterpretConvert<msptiActivityMarker*>(record);
    msptiActivityMarker* ptr = ReinterpretConvert<msptiActivityMarker*>(MsptiMalloc(sizeof(msptiActivityMarker), 8));
    memcpy(ptr, marker, sizeof(msptiActivityMarker));
    records.emplace_back(ptr);
}

std::string MetricMarkerProcess::AggregatedData()
{
    auto afterFilter = filter(records, [](std::shared_ptr<msptiActivityMarker> data) {
        return data->domain == "communcation";
    });
    
    auto deviceId2Data = groupBy(records, [](std::shared_ptr<msptiActivityMarker> data) {
        return data->
    });
}

void MetricMarkerProcess::Clear()
{
    records.Clear();
}
}
}
}