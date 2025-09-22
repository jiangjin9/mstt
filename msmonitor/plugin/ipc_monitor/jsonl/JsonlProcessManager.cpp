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

#include "jsonl/JsonlProcessManager.h"
#include <nlohmann/json.hpp>
#include "singleton.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
namespace {
std::string GetCommunicationDataTypeName(msptiCommunicationDataType dataType)
{
    static const std::unordered_map<msptiCommunicationDataType, std::string> HCCL_DATA_TYPE = {
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INT8, "INT8"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INT16, "INT16"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INT32, "INT32"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INT64, "INT64"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_UINT8, "UINT8"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_UINT16, "UINT16"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_UINT32, "UINT32"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_UINT64, "UINT64"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_FP16, "FP16"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_FP32, "FP32"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_FP64, "FP64"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_BFP16, "BFP16"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INT128, "INT128"},
        {msptiCommunicationDataType::MSPTI_ACTIVITY_COMMUNICATION_INVALID_TYPE, "INVALID_TYPE"}
    };
    auto it = HCCL_DATA_TYPE.find(dataType);
    return it != HCCL_DATA_TYPE.end() ? it->second : "INVALID_TYPE";
}

std::string GetMsmonitorJsonlName(const std::string &outputPath)
{
    auto identity = join({std::to_string(GetProcessId()), getCurrentTimestamp(), std::to_string(GetRankId())}, "_");
    return outputPath + "/msmonitor_" + identity + ".jsonl";
}
} // namecpace

void JsonlProcessManager::SetReportInterval(uint32_t interval)
{
    if (reportInterval_.load() != interval) {
        LOG(INFO) << "JsonlProcessManager SetReportInterval interval: " << interval;
        if (IsRunning()) {
            SaveData();
        }
        SetInterval(interval);
        reportInterval_.store(interval);
    }
}

void JsonlProcessManager::RunPreTask()
{
    sessionStartTime_ = getCurrentTimestamp64();
    fileName_ = GetMsmonitorJsonlName(savePath_);
}

void JsonlProcessManager::ExecuteTask()
{
    if (!SaveData()) {
        LOG(ERROR) << "JsonlProcessManager SaveData failed";
    }
}

bool JsonlProcessManager::CheckAndInitJsonl()
{
    std::lock_guard<std::mutex> lock(fileMutex_);
    if (!PathUtils::IsFileExist(fileName_)) {
        if (jsonlFile_.is_open()) {
            jsonlFile_.close();
        }
    }
    if (!jsonlFile_.is_open()) {
        if (!PathUtils::CreateFile(fileName_)) {
            LOG(ERROR) << "JsonlProcessManager create jsonl file failed";
            return false;
        }
        jsonlFile_.open(fileName_, std::ios::out | std::ios::app);
        if (!jsonlFile_.is_open()) {
            LOG(ERROR) << "JsonlProcessManager open jsonl file failed";
            return false;
        }
    }
    return true;
}

bool JsonlProcessManager::SaveData()
{
    if (!CheckAndInitJsonl()) {
        LOG(ERROR) << "JsonlProcessManager init jsonl file failed";
        return false;
    }

    std::vector<std::string> jsonlData;
    {
        std::lock_guard<std::mutex> lock(dataMutex_);
        SaveParallelGroupData();
        SaveRankDeviceData();
        jsonlData = std::move(jsonlData_);
        jsonlData_.clear();
    }

    if (!jsonlData.empty()) {
        for (const auto &data : jsonlData) {
            jsonlFile_ << data << std::endl;
        }
        jsonlFile_.flush();
    }

    return true;
}

bool JsonlProcessManager::SaveParallelGroupData()
{
    const std::string parallel_group_info_key = "parallel_group_info";
    auto iter = clusterConfigData.find(parallel_group_info_key);
    if (iter == clusterConfigData.end()) {
        LOG(WARNING) << "JsonlProcessManager SaveParallelGroupData parallel_group_info is not found";
        return true;
    }
    nlohmann::json json;
    json["kind"] = parallel_group_info_key;
    json["value"] = iter->second;
    jsonlData_.emplace_back(json.dump());
    return true;
}

bool JsonlProcessManager::SaveRankDeviceData()
{
    if (deviceSet_.empty()) {
        return false;
    }
    nlohmann::json json;
    json["kind"] = "rank_device_map";
    json["rank"] = GetRankId();
    json["device"] = std::vector<uint32_t>(deviceSet_.begin(), deviceSet_.end());
    jsonlData_.emplace_back(json.dump());
    return true;
}

void JsonlProcessManager::RunPostTask()
{
    SaveData();

    std::lock_guard<std::mutex> lock(dataMutex_);
    sessionStartTime_ = 0;
    reportInterval_.store(0);
    deviceSet_.clear();
    mstxRangeHostDataMap_.clear();
    mstxRangeDeviceDataMap_.clear();
    savePath_.clear();
    fileName_.clear();
    if (jsonlFile_.is_open()) {
        jsonlFile_.close();
    }
}

void JsonlProcessManager::ProcessApiData(msptiActivityApi *record)
{
    uint64_t endTime = record->end;
    if (endTime < sessionStartTime_) {
        return;
    }
    std::lock_guard<std::mutex> lock(dataMutex_);
    nlohmann::json json = {
        {"kind", "API"},
        {"name", std::string(record->name)},
        {"startNs", static_cast<uint64_t>(record->start)},
        {"endNs", endTime},
        {"processId", static_cast<uint32_t>(record->pt.processId)},
        {"threadId", static_cast<uint32_t>(record->pt.threadId)},
        {"correlationId", static_cast<uint64_t>(record->correlationId)}
    };
    jsonlData_.emplace_back(json.dump());
}

void JsonlProcessManager::ProcessCommunicationData(msptiActivityCommunication *record)
{
    uint64_t endTime = record->end;
    if (endTime < sessionStartTime_) {
        return;
    }
    std::lock_guard<std::mutex> lock(dataMutex_);
    uint32_t deviceId = record->ds.deviceId;
    nlohmann::json json = {
        {"kind", "Communication"},
        {"name", std::string(record->name)},
        {"startNs", static_cast<uint64_t>(record->start)},
        {"endNs", endTime},
        {"deviceId", deviceId},
        {"streamId", static_cast<uint32_t>(record->ds.streamId)},
        {"dataType", GetCommunicationDataTypeName(record->dataType)},
        {"count", static_cast<uint64_t>(record->count)},
        {"commName", std::string(record->commName)},
        {"algType", std::string(record->algType)},
        {"correlationId", static_cast<uint64_t>(record->correlationId)}
    };
    jsonlData_.emplace_back(json.dump());
    deviceSet_.insert(deviceId);
}

void JsonlProcessManager::ProcessKernelData(msptiActivityKernel *record)
{
    uint64_t endTime = record->end;
    if (endTime < sessionStartTime_) {
        return;
    }
    std::lock_guard<std::mutex> lock(dataMutex_);
    uint32_t deviceId = record->ds.deviceId;
    nlohmann::json json = {
        {"kind", "Kernel"},
        {"name", std::string(record->name)},
        {"startNs", static_cast<uint64_t>(record->start)},
        {"endNs", endTime},
        {"deviceId", deviceId},
        {"streamId", static_cast<uint32_t>(record->ds.streamId)},
        {"type", std::string(record->type)},
        {"correlationId", static_cast<uint64_t>(record->correlationId)}
    };
    jsonlData_.emplace_back(json.dump());
    deviceSet_.insert(deviceId);
}

void JsonlProcessManager::ProcessMstxData(msptiActivityMarker *record)
{
    if (record->timestamp < sessionStartTime_) {
        return;
    }
    std::lock_guard<std::mutex> lock(dataMutex_);
    if (record->sourceKind == msptiActivitySourceKind::MSPTI_ACTIVITY_SOURCE_KIND_HOST) {
        ProcessMstxHostData(record);
    } else if (record->sourceKind == msptiActivitySourceKind::MSPTI_ACTIVITY_SOURCE_KIND_DEVICE) {
        ProcessMstxDeviceData(record);
    }
}

void JsonlProcessManager::ProcessMstxHostData(msptiActivityMarker *record)
{
    uint64_t connectionId = record->id;
    uint64_t timestamp = record->timestamp;
    std::string message = record->name;
    std::string domain = record->domain;
    if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_INSTANTANEOUS ||
        record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_INSTANTANEOUS_WITH_DEVICE) {
        nlohmann::json json = {
            {"kind", "Marker"},
            {"sourceKind", "Host"},
            {"name", message},
            {"startNs", timestamp},
            {"endNs", timestamp},
            {"domain", domain},
            {"processId", static_cast<uint32_t>(record->objectId.pt.processId)},
            {"threadId", static_cast<uint32_t>(record->objectId.pt.threadId)},
            {"id", connectionId}
        };
        jsonlData_.emplace_back(json.dump());
        if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_INSTANTANEOUS_WITH_DEVICE) {
            mstxMarkerHostDataMap_.emplace(connectionId, MstxHostData{timestamp, domain, message});
        }
    } else if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_START ||
        record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_START_WITH_DEVICE) {
        mstxRangeHostDataMap_.emplace(connectionId, MstxHostData{timestamp, domain, message});
    } else if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_END ||
        record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_END_WITH_DEVICE) {
        auto it = mstxRangeHostDataMap_.find(connectionId);
        if (it != mstxRangeHostDataMap_.end()) {
            nlohmann::json json = {
                {"kind", "Marker"},
                {"sourceKind", "Host"},
                {"name", it->second.message},
                {"startNs", it->second.timestamp},
                {"endNs", timestamp},
                {"domain", it->second.domain},
                {"processId", static_cast<uint32_t>(record->objectId.pt.processId)},
                {"threadId", static_cast<uint32_t>(record->objectId.pt.threadId)},
                {"id", connectionId}
            };
            jsonlData_.emplace_back(json.dump());
            if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_END) {
                mstxRangeHostDataMap_.erase(it);
            }
        }
    }
}

void JsonlProcessManager::ProcessMstxDeviceData(msptiActivityMarker *record)
{
    uint64_t connectionId = record->id;
    uint64_t timestamp = record->timestamp;
    uint32_t deviceId = static_cast<uint32_t>(record->objectId.ds.deviceId);
    if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_INSTANTANEOUS_WITH_DEVICE) {
        auto it = mstxMarkerHostDataMap_.find(connectionId);
        std::string message, domain;
        if (it != mstxMarkerHostDataMap_.end()) {
            message = std::move(it->second.message);
            domain = std::move(it->second.domain);
            mstxMarkerHostDataMap_.erase(it);
        } else {
            message = std::string(record->name);
            domain = std::string(record->domain);
        }
        nlohmann::json json = {
            {"kind", "Marker"},
            {"sourceKind", "Device"},
            {"name", message},
            {"startNs", timestamp},
            {"endNs", timestamp},
            {"domain", domain},
            {"deviceId", deviceId},
            {"streamId", static_cast<uint32_t>(record->objectId.ds.streamId)},
            {"id", connectionId}
        };
        jsonlData_.emplace_back(json.dump());
    } else if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_START_WITH_DEVICE) {
        mstxRangeDeviceDataMap_.emplace(connectionId, MstxDeviceData{timestamp});
    } else if (record->flag == msptiActivityFlag::MSPTI_ACTIVITY_FLAG_MARKER_END_WITH_DEVICE) {
        auto it = mstxRangeDeviceDataMap_.find(connectionId);
        if (it != mstxRangeDeviceDataMap_.end()) {
            std::string message, domain;
            auto hostIt = mstxRangeHostDataMap_.find(connectionId);
            if (hostIt != mstxRangeHostDataMap_.end()) {
                message = std::move(hostIt->second.message);
                domain = std::move(hostIt->second.domain);
                mstxRangeHostDataMap_.erase(hostIt);
            } else {
                message = std::string(record->name);
                domain = std::string(record->domain);
            }
            nlohmann::json json = {
                {"kind", "Marker"},
                {"sourceKind", "Device"},
                {"name", message},
                {"startNs", it->second.timestamp},
                {"endNs", timestamp},
                {"domain", domain},
                {"deviceId", deviceId},
                {"streamId", static_cast<uint32_t>(record->objectId.ds.streamId)},
                {"id", connectionId}
            };
            jsonlData_.emplace_back(json.dump());
            mstxRangeDeviceDataMap_.erase(it);
        }
    }
    deviceSet_.insert(deviceId);
}

ErrCode JsonlProcessManager::ConsumeMsptiData(msptiActivity *record)
{
    if (record == nullptr) {
        LOG(ERROR) << "JsonlProcessManager::ConsumeMsptiData record is null";
        return ErrCode::VALUE;
    }
    switch (record->kind) {
        case msptiActivityKind::MSPTI_ACTIVITY_KIND_API:
            ProcessApiData(ReinterpretConvert<msptiActivityApi*>(record));
            break;
        case msptiActivityKind::MSPTI_ACTIVITY_KIND_COMMUNICATION:
            ProcessCommunicationData(ReinterpretConvert<msptiActivityCommunication*>(record));
            break;
        case msptiActivityKind::MSPTI_ACTIVITY_KIND_KERNEL:
            ProcessKernelData(ReinterpretConvert<msptiActivityKernel*>(record));
            break;
        case msptiActivityKind::MSPTI_ACTIVITY_KIND_MARKER:
            ProcessMstxData(ReinterpretConvert<msptiActivityMarker*>(record));
            break;
        default:
            LOG(WARNING) << record->kind << " is not supported for JsonlProcessManager";
            break;
    }
    return ErrCode::SUC;
}
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu
