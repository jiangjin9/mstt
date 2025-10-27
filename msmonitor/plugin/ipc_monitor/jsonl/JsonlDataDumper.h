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

#ifndef MSMONITOR_JSONL_DATA_DUMPER_H_
#define MSMONITOR_JSONL_DATA_DUMPER_H_

#include <atomic>
#include <memory>
#include <mutex>
#include <string>
#include <nlohmann/json.hpp>
#include "thread.h"
#include "RingBuffer.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace jsonl {
constexpr uint32_t kDefaultRingBuffer = 1024;
constexpr uint32_t kBatchMaxLen = 10 * 1024 * 1024; // 10 MB
constexpr uint32_t kMaxWaitTimeUs = 1024;
constexpr uint32_t kNotifyInterval = 256;

class JsonlDataDumper : public Thread {
public:
    explicit JsonlDataDumper();
    virtual ~JsonlDataDumper();
    void Init(const std::string &path, size_t capacity);
    void UnInit();
    void Report(std::unique_ptr<nlohmann::json> data);
    void Start();
    void Stop();

private:
    void Flush();
    void Dump(const std::string &data);
    void Run();
    void GatherAndDumpData();

private:
    std::string path_;
    std::atomic<bool> start_;
    std::atomic<bool> init_;
    RingBuffer<std::unique_ptr<nlohmann::json>> data_chunk_buf_;
    std::unordered_map<std::string, FILE *> fd_map_;
};
} // namespace jsonl
} // namespace ipc_monitor
} // namespace dynolog_npu

#endif // MSMONITOR_JSONL_DATA_DUMPER_H_
