/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
#include "MetricMarkProcess.h"

#include <nlohmann/json.hpp>
#include <glog/logging.h>
#include <numeric>

#include "utils.h"


namespace dynolog_npu {
namespace ipc_monitor {
namespace metric {

constexpr size_t COMPLETE_RANGE_DATA_SIZE = 4;

std::string MarkMetric::seriesToJson()
{
    nlohmann::json jsonMsg;
    jsonMsg["name"] = name;
    jsonMsg["sourceKind"] = sourceKind;
    jsonMsg["duration"] = duration;
    jsonMsg["timestamp"] = timestamp;
    jsonMsg["id1"] = id1;
    jsonMsg["id2"] = id2;
    return jsonMsg.dump();
}

bool MetricMarkProcess::TransMarkData2Range(const std::vector<std::shared_ptr<msptiActivityMarker>>& markDatas,
    std::vector<RangeMarkData>& rangemarkData)
{
    if (markDatas.size() != COMPLETE_RANGE_DATA_SIZE) {
        return false;
    }
    RangeMarkData hostMarkData;
    hostMarkData.sourceKind = "host";
    RangeMarkData deviceMarkData;
    deviceMarkData.sourceKind = "device";
    for (auto& activityMarker: markDatas) {
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_START_WITH_DEVICE) {
            if (activityMarker->sourceKind == MSPTI_ACTIVITY_SOURCE_KIND_DEVICE) {
                deviceMarkData.id.ds.deviceId = activityMarker->objectId.ds.deviceId;
                deviceMarkData.id.ds.streamId = activityMarker->objectId.ds.streamId;
                deviceMarkData.start = activityMarker->timestamp;
            } else {
                deviceMarkData.name = activityMarker->name;
                hostMarkData.name = activityMarker->name;
                hostMarkData.start = activityMarker->timestamp;
                hostMarkData.id.pt.processId = activityMarker->objectId.pt.processId;
                hostMarkData.id.pt.threadId = activityMarker->objectId.pt.threadId;
            }
        }
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_END_WITH_DEVICE) {
            if (activityMarker->sourceKind == MSPTI_ACTIVITY_SOURCE_KIND_DEVICE) {
                deviceMarkData.end = activityMarker->timestamp;
            } else {
                hostMarkData.end = activityMarker->timestamp;
            }
        }
    }
    rangemarkData.emplace_back(std::move(hostMarkData));
    rangemarkData.emplace_back(std::move(deviceMarkData));
    auto markId = markDatas[0]->id;
    id2Marker.erase(markId);
    return true;
}

void MetricMarkProcess::ConsumeMsptiData(msptiActivity *record)
{
    msptiActivityMarker* markerData = ReinterpretConvert<msptiActivityMarker*>(record);
    std::shared_ptr<msptiActivityMarker> tmp;
    MakeSharedPtr(tmp);
    if (tmp == nullptr || memcpy_s(tmp.get(), sizeof(msptiActivityMarker), markerData, sizeof(msptiActivityMarker)) != EOK) {
        LOG(ERROR) << "memcpy_s failed " << IPC_ERROR(ErrCode::MEMORY);
        return;
    }
    {
        std::unique_lock<std::mutex> lock(dataMutex);
        records.emplace_back(std::move(tmp));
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
    for (auto& record: copyRecords) {
        id2Marker[record->id].emplace_back(std::move(record));
    }
    std::vector<RangeMarkData> rangeDatas;
    for (auto pair = id2Marker.rbegin(); pair != id2Marker.rend(); ++pair) {
        TransMarkData2Range(pair->second, rangeDatas);
    }

    std::vector<MarkMetric> ans;
    for (auto& data: rangeDatas) {
        MarkMetric markMetric{};
        markMetric.name = data.name;
        markMetric.sourceKind = data.sourceKind;
        markMetric.id1 = data.id.ds.deviceId;
        markMetric.id2 = data.id.ds.streamId;
        markMetric.duration = (data.end - data.start) / 1000000; // Convert to microseconds
        markMetric.timestamp = data.start / 1000000; // Convert to microseconds
        ans.emplace_back(markMetric);
    }
    std::sort(ans.begin(), ans.end(), [](const MarkMetric& a, const MarkMetric& b) {
        return a.timestamp < b.timestamp;
    });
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
    domainMsg.clear();
    id2Marker.clear();
}
}
}
}
