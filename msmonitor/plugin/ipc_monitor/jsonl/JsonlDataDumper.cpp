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

#include <sys/types.h>
#include <sys/stat.h>
#include <unistd.h>
#include <algorithm>
#include "utils.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
namespace {
uint32_t GetRotateLogLines()
{
    constexpr uint32_t DEFAULT_LINES = 1024 * 16;
    constexpr uint32_t MAX_LINES = 1024 * 512;
    constexpr uint32_t MIN_LINES = 1024;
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

uint32_t GetRotateLogMaxFiles()
{
    constexpr uint32_t DEFAULT_ROTATE_FILES = 10;
    constexpr uint32_t MIN_ROTATE_FILES = 2;
    const char* maxFilesEnvVal = std::getenv("MSMONITOR_JSONL_ROTATE_LOG_FILES");
    std::string maxFilesStr = (maxFilesEnvVal != nullptr ? maxFilesEnvVal : "");
    uint32_t maxFiles = DEFAULT_ROTATE_FILES;
    if (!maxFilesStr.empty()) {
        if (Str2Uint32(maxFiles, maxFilesStr)) {
            maxFiles = std::max(MIN_ROTATE_FILES, maxFiles);
            return maxFiles;
        } else {
            LOG(WARNING) << "Jsonl GetRotateLogMaxFiles invalid maxFiles: " << maxFilesStr
                         << ", use default maxFiles: " << DEFAULT_ROTATE_FILES;
        }
    }
    return DEFAULT_ROTATE_FILES;
}
}

void JsonlDataDumper::Init(const std::string &dirPath, size_t capacity = kDefaultRingBuffer)
{
    dumpDir_ = dirPath;
    data_buf_.Init(capacity);
    init_.store(true);
    auto logLines = GetRotateLogLines();
    auto maxFiles = GetRotateLogMaxFiles();
    rotate_logger_ = std::make_unique<RotateLogger>(dumpDir_, logLines, maxFiles);
    LOG(INFO) << "JsonlDataDumper Init, logLines: " << logLines << ", maxFiles: " << maxFiles;
}

void JsonlDataDumper::UnInit()
{
    if (init_.load()) {
        data_buf_.UnInit();
        init_.store(false);
        start_.store(false);
        if (rotate_logger_ != nullptr) {
            rotate_logger_->UnInit();
        }
    }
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
    uint32_t batchSize = 0;
    while (batchSize < kNotifyInterval) {
        std::unique_ptr<nlohmann::json> json = nullptr;
        if (!data_buf_.Pop(json) || json == nullptr) {
            break;
        }
        std::string encodeData = json->dump() + "\n";
        rotate_logger_->Log(encodeData);
        ++batchSize;
    }
}

void JsonlDataDumper::Run()
{
    while (true) {
        if (!start_.load()) {
            break;
        }
        if (data_buf_.Size() > kNotifyInterval) {
            DumpData();
        } else {
            usleep(kMaxWaitTimeUs);
        }
    }
}

void JsonlDataDumper::Flush()
{
    while (data_buf_.Size() != 0) {
        DumpData();
    }
}

void JsonlDataDumper::Record(std::unique_ptr<nlohmann::json> data)
{
    if (!start_.load() || data == nullptr) {
        return;
    }
    data_buf_.Push(std::move(data));
}
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu
