#include "MetricMarkProcess.h"

#include <nlohmann/json.hpp>
#include <glog/logging.h>
#include <numeric>

#include "utils.h"


namespace dynolog_npu {
namespace ipc_monitor{
namespace metric {

std::string MarkMetric::seriesToJson()
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Marker";
    jsonMsg["deviceId"] = deviceId;
    jsonMsg["name"] = name;
    jsonMsg["domain"] = domain;
    jsonMsg["duration"] = duration;
    jsonMsg["timestamp"] = timestamp;
    return jsonMsg.dump();
}

bool TransMarkData2Range(const std::vector<std::shared_ptr<msptiActivityMarker>>& markDatas, 
                         RangeMarkData& rangemarkData) {
    for (auto& activityMarker: markDatas) {
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_START_WITH_DEVICE) {
            rangemarkData.deviceStart = activityMarker->timestamp;
        }
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_END_WITH_DEVICE) {
            rangemarkData.deviceEnd = activityMarker->timestamp;
        }
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_START) {
            rangemarkData.start = activityMarker->timestamp;
            rangemarkData.domain = std::string(activityMarker->domain);
            rangemarkData.name = std::string(activityMarker->name);
        }
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_END) {
            rangemarkData.end = activityMarker->timestamp;
        }
    }
    if (rangemarkData.deviceEnd && rangemarkData.deviceStart) {
        return true;
    }
    return false;
}

void MetricMarkProcess::ConsumeMsptiData(msptiActivity *record) 
{
    msptiActivityMarker* apiData = ReinterpretConvert<msptiActivityMarker*>(record);
    msptiActivityMarker* tmp = ReinterpretConvert<msptiActivityMarker*>(MsptiMalloc(sizeof(msptiActivityMarker), ALIGN_SIZE));
    memcpy(tmp, apiData, sizeof(msptiActivityMarker));
    {
        std::unique_lock<std::mutex> lock(dataMutex);
        records.emplace_back(tmp);
    }
    
}

std::vector<MarkMetric> MetricMarkProcess::AggregatedData()
{   
    std::vector<std::shared_ptr<msptiActivityMarker>> copyRecords;
    {
        std::unique_lock<std::mutex> lock(dataMutex);
        copyRecords = std::move(records);
        records.clear();
    }
    std::unordered_map<uint64_t, std::vector<std::shared_ptr<msptiActivityMarker>>> markId2Data = 
        groupby(copyRecords, [](std::shared_ptr<msptiActivityMarker> data) -> uint64_t {
            return data->id;
        });
    std::vector<RangeMarkData> rangeDatas;
    for (auto& pair: markId2Data) {
        auto markId = pair.first;
        auto markDatas = pair.second;
        RangeMarkData rangeMark{};
        if (TransMarkData2Range(markDatas, rangeMark)) {
            rangeDatas.emplace_back(rangeMark);
        }
    }

    std::unordered_map<std::string, std::vector<RangeMarkData>> domain2RangeData = 
        groupby(rangeDatas, [](const RangeMarkData& data) -> std::string {
            return data.domain;
        });
    std::vector<MarkMetric> ans;
    for (auto& pair: domain2RangeData) {
        MarkMetric markMetric{};
        auto domainName = pair.first;
        auto rangeDatas = pair.second;
        markMetric.deviceId = rangeDatas[0].deviceId;
        markMetric.name = rangeDatas[0].name;
        markMetric.timestamp = getCurrentTimestamp64();
        markMetric.duration = std::accumulate(rangeDatas.begin(), rangeDatas.end(), 0,
                            [](uint64_t acc, const RangeMarkData& rangeData) {
                                if (rangeData.deviceEnd && rangeData.deviceStart) {
                                    LOG(INFO) << "rangeData fail, domain name is" << rangeData.domain;
                                    return acc;
                                }
                                return acc + rangeData.deviceEnd - rangeData.deviceStart;
                            });
        ans.emplace_back(markMetric);
    }
    return ans;
}

void MetricMarkProcess::SendProcessMessage()
{
    auto afterAggregated = AggregatedData();
    for (auto& metric: afterAggregated) {
        SendMessage(metric.seriesToJson());
    }
}

void MetricMarkProcess::Clear()
{
    records.clear();
}
}
}
}