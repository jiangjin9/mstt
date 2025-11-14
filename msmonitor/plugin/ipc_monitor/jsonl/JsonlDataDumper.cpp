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

#include "jsonl/JsonlDataDumper.h"
#include <algorithm>
#include "utils.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
namespace {
uint32_t GetRotateLogLines()
{
    constexpr uint32_t DEFAULT_LINES = 10000;
    constexpr uint32_t MAX_LINES = 500000;
    constexpr uint32_t MIN_LINES = 100;
    const char* linesEnvVal = std::getenv("MSMONITOR_JSONL_ROTATE_LOG_LINES");
    std::string linesStr = (linesEnvVal != nullptr ? linesEnvVal : "");
    uint32_t lines = DEFAULT_LINES;
    if (!linesStr.empty()) {
        if (Str2Uint32(lines, linesStr)) {
            lines = std::clamp(lines, MIN_LINES, MAX_LINES);
            return lines;
        } else {
            LOG(WARNING) << "Jsonl GetRotateLogLines invalid lines: " << linesStr
                         << ", use default lines: " << DEFAULT_LINES;
        }
    }
    return DEFAULT_LINES;
}

std::string GetMsmonitorJsonlName(const std::string &outputPath)
{
    auto identity = join({std::to_string(GetProcessId()), getCurrentTimestamp(), std::to_string(GetRankId())}, "_");
    return outputPath + "/msmonitor_" + identity + ".jsonl";
}
}

void JsonlDataDumper::Init(const std::string &dirPath, size_t capacity, uint32_t maxDumpIntervalMs)
{
    dumpDir_ = dirPath;
    dataBuf_.Init(capacity);
    init_.store(true);
    maxDumpIntervalMs_ = std::chrono::milliseconds(maxDumpIntervalMs);
    lastDumpTime_ = std::chrono::steady_clock::now();
    maxLines_ = GetRotateLogLines();
    LOG(INFO) << "JsonlDataDumper Init, logLines: " << maxLines_;
}

void JsonlDataDumper::UnInit()
{
    if (init_.load()) {
        dataBuf_.UnInit();
        init_.store(false);
        start_.store(false);
    }
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
    curLines_ = 0;
}

void JsonlDataDumper::Start()
{
    if (!init_.load() || Thread::Start() != 0) {
        return;
    }
    start_.store(true);
}

void JsonlDataDumper::Stop()
{
    if (start_.load() == true) {
        start_.store(false);
        Thread::Stop();
    }
    Flush();
}

void JsonlDataDumper::DumpData()
{
    for (uint32_t i = 0; i < kNotifyInterval; ++i) {
        std::unique_ptr<nlohmann::json> json = nullptr;
        if (!dataBuf_.Pop(json) || json == nullptr) {
            break;
        }
        std::string encodeData = json->dump() + "\n";
        DumpLine(std::move(encodeData));
    }
    lastDumpTime_ = std::chrono::steady_clock::now();
}

void JsonlDataDumper::DumpLine(std::string message)
{
    if (message.empty()) {
        LOG(WARNING) << "Empty message";
        return;
    }
    if (curLines_ >= maxLines_) {
        RotateFile();
    }
    if (logFile_ == nullptr && !OpenNewFile()) {
        LOG(ERROR) << "JsonlDataDumper open new log file failed";
        return;
    }
    std::fwrite(message.c_str(), sizeof(char), message.size(), logFile_);
    ++curLines_;
}

void JsonlDataDumper::Run()
{
    while (true) {
        if (!start_.load()) {
            break;
        }
        if (dataBuf_.Size() > kNotifyInterval) {
            DumpData();
        } else {
            auto curTime = std::chrono::steady_clock::now();
            if (std::chrono::duration_cast<std::chrono::milliseconds>(curTime - lastDumpTime_) >= maxDumpIntervalMs_) {
                DumpData();
            } else {
                usleep(kMaxWaitTimeUs);
            }
        }
    }
}

void JsonlDataDumper::Flush()
{
    while (dataBuf_.Size() != 0) {
        DumpData();
    }
}

void JsonlDataDumper::Record(std::unique_ptr<nlohmann::json> data)
{
    if (!start_.load() || data == nullptr) {
        return;
    }
    dataBuf_.Push(std::move(data));
}

bool JsonlDataDumper::OpenNewFile()
{
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
    auto fileName = GetMsmonitorJsonlName(dumpDir_);
    if (!PathUtils::CreateFile(fileName)) {
        LOG(ERROR) << "JsonlDataDumper create log file failed, path: " << fileName;
        return false;
    }
    logFile_ = std::fopen(fileName.c_str(), "ab");
    if (logFile_ == nullptr) {
        LOG(ERROR) << "JsonlDataDumper open log file failed, path: " << fileName;
        return false;
    }
    curLines_ = 0;
    return true;
}

void JsonlDataDumper::RotateFile()
{
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
    OpenNewFile();
}
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu
