#include "metric/MetricAPIProcess.h"
#include "utils.h"
#include "numeric"
#include <nlohmann/json.hpp>

namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

std::string ApiMetric::seriesToJson()
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "msptiActivityApi";
    jsonMsg["deviceId"] = -1;
    jsonMsg["duration"] = duration;
    jsonMsg["timestamp"] = timestamp;
    return jsonMsg.dump();
}

void MetricApiProcess::ConsumeMsptiData(msptiActivity *record) 
{
    msptiActivityApi* apiData = ReinterpretConvert<msptiActivityApi>(record);
    msptiActivityApi* tmp = ReinterpretConvert<msptiActivityApi>(MsptiMalloc(sizeof(msptiActivityApi)), 8);
    memcpy(ptr, apiData, sizeof(msptiActivityApi));
    records.emplace_back(ptr);
}

std::string MetricApiProcess::AggregatedData()
{
    ApiMetric apiMetric{};
    auto ans = std::accumulate(records.begin(), records.end(), 0,
                [](int acc, std::shared_ptr<msptiActivityApi> api) {
                    return acc + api->end - api->start;
                });
    apiMetric.duration = ans;
    apiMetric.deviceId = -1;
    apiMetric.timesatmp = getCurrentTimestamp();
    return apiMetric.seriesToJson();
}

void MetricApiProcess::Clear()
{
    records.clear();
}
}
}
}