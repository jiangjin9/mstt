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

#ifndef SAVE_TENSOR_H
#define SAVE_TENSOR_H

#include <set>
#include <string>
#include <vector>

#include "utils/DataType.h"

namespace TensorSpace {
    bool IsOpidMatch(const std::vector<int64_t> &ids, const std::string &opidStr);
    bool IsOpNameMatch(const std::string &optype, const std::string &opNameStr);
    bool IsExpectedTensor(const Types::TensorInfo &inputFile);
    void Save(const Types::TensorInfo &inputFile);
} // namespace TensorSpace

#endif
