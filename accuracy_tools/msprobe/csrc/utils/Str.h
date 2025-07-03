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

#ifndef STR_METHOD_H
#define STR_METHOD_H

#include <iterator>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

#include "nlohmann/json.hpp"

namespace StrSpace {
    using ordered_json = nlohmann::ordered_json;

    std::string GetEnvVar(const char *varName);
    std::vector<std::string> Split(const std::string &inputString, const std::string &delimiter);
    uint64_t Str2Int(const char *inputString, const uint64_t &defaultValue, const char *tag);
    std::vector<size_t> SplitToInt(const std::string &inputString, const std::string &delimiter);
    std::vector<uint64_t>
    Str2IntForVector(const std::vector<std::string> &strVec, const int &defaultValue, const char *tag);
    bool IsValueInGoal(const char *varName, const uint64_t &query);
    bool IsValueInGoal(const char *varName, const std::string &query);

    bool IsPrefix(const std::string &str, const std::string &prefix);
    bool IsSuffix(const std::string &str, const std::string &suffix);
    std::string ToLower(const std::string &input);
    bool IsStringLengthSafety(const std::string &ss);
    bool IsStringLengthSafety(const std::vector<std::string> &vec);
    ordered_json Str2Json(const std::string &value);
    std::unordered_map<std::string, std::string>
    Str2Map(const std::string &line, const std::string &delimiter, const std::string joint);

    template <typename Container> std::string Join(const Container &container, const std::string &delimiter) {
        std::stringstream ss;
        auto it = container.begin();
        if (it != container.end()) {
            ss << *it;
            ++it;
        }
        for (; it != container.end(); ++it) {
            ss << delimiter; // 确保 delimiter 是 std::string
            ss << *it;
        }
        return ss.str();
    }
} // namespace StrSpace

#endif
