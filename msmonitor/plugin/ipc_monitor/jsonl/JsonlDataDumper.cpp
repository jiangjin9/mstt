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

void JsonlDataDumper::Init(const std::string &dirPath, size_t capacity = kDefaultRingBuffer)
{
    dumpDir_ = dirPath;
    data_buf_.Init(capacity);
    init_.store(true);
    rotate_logger_ = std::make_unique<RotateLogger>(dumpDir_, 1000, 5);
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
