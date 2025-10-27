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
#include "utils.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
JsonlDataDumper::JsonlDataDumper() : path_(""), start_(false), init_(false) {}

JsonlDataDumper::~JsonlDataDumper()
{
    UnInit();
}

void JsonlDataDumper::Init(const std::string &path, size_t capacity = kDefaultRingBuffer)
{
    path_ = path;
    data_chunk_buf_.Init(capacity);
    init_.store(true);
}

void JsonlDataDumper::UnInit()
{
    if (init_.load()) {
        data_chunk_buf_.UnInit();
        init_.store(false);
        start_.store(false);
        for (auto &f : fd_map_) {
            if (f.second != nullptr) {
                fclose(f.second);
                f.second = nullptr;
            }
        }
        fd_map_.clear();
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

void JsonlDataDumper::GatherAndDumpData()
{
    std::string data;
    uint64_t batchSize = 0;
    while (batchSize < kBatchMaxLen) {
        std::unique_ptr<nlohmann::json> json = nullptr;
        if (!data_chunk_buf_.Pop(json) || json == nullptr) {
            break;
        }
        std::string encodeData = json->dump() + "\n";
        batchSize += encodeData.length();
        data.append(std::move(encodeData));
    }
    if (data.size() > 0) {
        Dump(data);
    }
}

void JsonlDataDumper::Run()
{
    while (true) {
        if (!start_.load()) {
            break;
        }
        if (data_chunk_buf_.Size() > kNotifyInterval) {
            GatherAndDumpData();
        } else {
            usleep(kMaxWaitTimeUs);
        }
    }
}

void JsonlDataDumper::Flush()
{
    while (data_chunk_buf_.Size() != 0) {
        GatherAndDumpData();
    }
}

void JsonlDataDumper::Report(std::unique_ptr<nlohmann::json> data)
{
    if (!start_.load() || data == nullptr) {
        return;
    }
    data_chunk_buf_.Push(std::move(data));
}

void JsonlDataDumper::Dump(const std::string &data)
{
    FILE *fd = nullptr;
    const std::string dump_file = path_;
    auto iter = fd_map_.find(dump_file);
    if (iter == fd_map_.end()) {
        if (!PathUtils::IsFileExist(dump_file) && !PathUtils::CreateFile(dump_file)) {
            LOG(ERROR) << "JsonlDataDumper cerate file failed: " << dump_file;
            return;
        }
        fd = fopen(dump_file.c_str(), "ab");
        if (fd == nullptr) {
            LOG(ERROR) << "JsonlDataDumper open file failed: " << dump_file;
            return;
        }
        fd_map_.insert({ dump_file, fd });
    } else {
        fd = iter->second;
    }
    fwrite(data.data(), sizeof(char), data.size(), fd);
}
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu
