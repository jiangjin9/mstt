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
    jsonMsg["pid"] = pid;
    jsonMsg["did"] = deviceId;
    jsonMsg["hst"] = start;
    jsonMsg["hed"] = end;
    jsonMsg["dst"] = devStart;
    jsonMsg["ded"] = devEnd;
    return jsonMsg.dump();
}

bool MetricMarkProcess::TransMarkData2Range(const std::vector<std::shared_ptr<msptiActivityMarker>>& markDatas,
    RangeMarkData& rangemarkData)
{
    for (auto &data : markDatas) {
        LOG(INFO) << "id: " << data->id << ", sourceKind: " << data->sourceKind;
    }
    if (markDatas.size() != COMPLETE_RANGE_DATA_SIZE) {
        return false;
    }

    for (auto& activityMarker: markDatas) {
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_START_WITH_DEVICE) {
            if (activityMarker->sourceKind == MSPTI_ACTIVITY_SOURCE_KIND_DEVICE) {
                rangemarkData.deviceId = activityMarker->objectId.ds.deviceId;
                rangemarkData.deviceStart = activityMarker->timestamp;
            } else {
                rangemarkData.start = activityMarker->timestamp;
                rangemarkData.name = activityMarker->name;
                rangemarkData.pid = activityMarker->objectId.pt.processId;
            }
        }
        if (activityMarker->flag == MSPTI_ACTIVITY_FLAG_MARKER_END_WITH_DEVICE) {
            if (activityMarker->sourceKind == MSPTI_ACTIVITY_SOURCE_KIND_DEVICE) {
                rangemarkData.deviceEnd = activityMarker->timestamp;
            } else {
                rangemarkData.end = activityMarker->timestamp;
            }
        }
    }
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
        RangeMarkData rangeMark{};
        if (TransMarkData2Range(pair->second, rangeMark)) {
            rangeDatas.emplace_back(rangeMark);
        }
    }

    std::vector<MarkMetric> ans;
    MarkMetric metric;
    for (const auto& data : rangeDatas) {
        if (data.name.find("step") != std::string::npos) {
            size_t pos = data.name.find(' ');
            metric.name = data.name.substr(pos + 1);
        } else {
            metric.name = data.name;
        }
        metric.start = data.start;
        metric.end = data.end;
        metric.devStart = data.deviceStart;
        metric.devEnd = data.deviceEnd;
        metric.deviceId = data.deviceId;
        metric.pid = data.pid;
        ans.emplace_back(metric);
    }
    std::sort(ans.begin(), ans.end(),
        [](const MarkMetric& a, const MarkMetric& b) { return a.start < b.start; });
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
