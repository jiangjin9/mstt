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

#include "RotateLogger.h"
#include <algorithm>
#include <filesystem>
#include <glog/logging.h>
#include "utils/utils.h"

namespace fs = std::filesystem;

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
namespace {
std::string GetMsmonitorJsonlName(const std::string &outputPath)
{
    auto identity = join({std::to_string(GetProcessId()), getCurrentTimestamp(), std::to_string(GetRankId())}, "_");
    return outputPath + "/msmonitor_" + identity + ".jsonl";
}
}

RotateLogger::~RotateLogger()
{
    UnInit();
}

void RotateLogger::UnInit()
{
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
}

void RotateLogger::Log(std::string message)
{
    if (message.empty()) {
        LOG(WARNING) << "Empty message";
        return;
    }
    if (curLines_ >= maxLines_) {
        Rotate();
    }
    if (logFile_ == nullptr && !OpenNewFile()) {
        LOG(ERROR) << "RotateLogger open new log file failed";
        return;
    }
    message.append("\n");
    std::fwrite(message.c_str(), sizeof(char), message.size(), logFile_);
    ++curLines_;
}

bool RotateLogger::OpenNewFile()
{
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
    auto fileName = GetMsmonitorJsonlName(logDir_);
    if (!PathUtils::CreateFile(fileName)) {
        LOG(ERROR) << "RotateLogger create log file failed, path: " << fileName;
        return false;
    }
    logFile_ = std::fopen(fileName.c_str(), "ab");
    if (logFile_ == nullptr) {
        LOG(ERROR) << "RotateLogger open log file failed, path: " << fileName;
        return false;
    }
    curLines_ = 0;
    return true;
}

void RotateLogger::Rotate()
{
    if (logFile_ != nullptr) {
        std::fclose(logFile_);
        logFile_ = nullptr;
    }
    ManageFiles();
    OpenNewFile();
}

void RotateLogger::ManageFiles()
{
    const std::string prefix = "msmonitor_" + std::to_string(GetProcessId()) + "_";
    std::vector<fs::path> jsonlFiles;
    for (const auto& file : fs::directory_iterator(logDir_)) {
        if (file.path().extension() == ".jsonl" &&
            file.path().filename().string().find(prefix) == 0 &&
            PathUtils::IsOwner(file.path().string())) {
            jsonlFiles.emplace_back(file.path());
        }
    }
    if (jsonlFiles.size() <= maxFiles_) {
        return;
    }
    std::sort(jsonlFiles.begin(), jsonlFiles.end(), [](const fs::path &a, const fs::path &b) {
        return fs::last_write_time(a) < fs::last_write_time(b);
    });
    auto filesToRemove = jsonlFiles.size() - maxFiles_ + 1;
    for (size_t i = 0; i < filesToRemove; ++i) {
        std::error_code ec;
        if (!fs::remove(jsonlFiles[i], ec)) {
            LOG(ERROR) << "RotateLogger remove log file failed, path: " << jsonlFiles[i] << ", error: " << ec.message();
        } else {
            LOG(INFO) << "RotateLogger remove log file, path: " << jsonlFiles[i];
        }
    }
}
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu
