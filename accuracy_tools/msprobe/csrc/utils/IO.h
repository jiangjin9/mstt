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

#ifndef IO_H
#define IO_H

#include <vector>

#include "nlohmann/json.hpp"

#include "utils/DataType.h"
#include "utils/Path.h"

namespace Utility {
    using json = nlohmann::json;
    using ordered_json = nlohmann::ordered_json;

    extern const std::unordered_map<std::string, Types::DTypeInfo> dtypeMap;

    void SaveJson(const ordered_json &data, const std::string &path, const std::ios_base::openmode &mode);
    void
    SaveBytes(const uint8_t *data, const fs::path &path, const uint64_t &dataSize, const std::ios_base::openmode &mode);
    void SaveNpy(const std::string &dtypeKey,
                 const std::vector<size_t> &shape,
                 const void *data,
                 const uint64_t &dataSize,
                 const std::string &path);
    void SaveTxt(const std::string &data, const std::string &path, const std::ios_base::openmode &mode);
} // namespace Utility

#endif
