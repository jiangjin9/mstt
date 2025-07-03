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

#ifndef SAVE_TILING_H
#define SAVE_TILING_H

#include <string>
#include <vector>

#include "atb_probe/Override.h"

namespace atb {
    namespace ExtraSpace {
        bool IsSaveTiling();
        bool IsValidParam(const uint8_t *data, const uint64_t &dataSize, const std::string &filePath);
        void SaveTiling(const uint8_t *data, const uint64_t &dataSize, const std::string &filePath);
        void SaveCpuProf(const uint64_t &executeCount, const std::string &opName, const std::string &st);
        void SaveInfo(const uint64_t &executeCount, const atb::Probe::OpInfo &opInfo, const std::string &fileName);
        bool IsSaveParam();
    } // namespace ExtraSpace
} // namespace atb

#endif
