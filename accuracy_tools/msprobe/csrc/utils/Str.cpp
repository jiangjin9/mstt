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

#include "utils/Str.h"

#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>

#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/Exception.h"
#include "utils/Log.h"

namespace StrSpace {
    const uint16_t MAX_LENGTH = 512;

    std::string GetEnvVar(const char *varName) {
        const char *envVar = std::getenv(varName);
        return (envVar != nullptr) ? std::string(envVar) : "";
    }

    std::vector<std::string> Split(const std::string &inputString, const std::string &delimiter) {
        if (delimiter.empty()) {
            throw Utility::MsprobeException("delimiter is null.");
        }
        std::vector<std::string> tokens;
        size_t start = 0, end = 0;
        while ((end = inputString.find(delimiter, start)) != std::string::npos) {
            if (end != start) {
                tokens.push_back(inputString.substr(start, end - start));
            }
            start = end + delimiter.length();
        }
        if (start < inputString.length()) {
            tokens.push_back(inputString.substr(start));
        }
        return tokens;
    }

    uint64_t Str2Int(const char *inputString, const uint64_t &defaultValue, const char *tag) {
        std::string tagStr = (tag != nullptr) ? std::string(tag) : "null";
        std::string tagInfo = "<" + tagStr + ">";
        if (inputString == nullptr) {
            LOG_WARNING << "Input string is null. " << tagInfo << " Using default value: " << defaultValue;
            return defaultValue;
        }
        std::string str(inputString);
        if (str.empty()) {
            LOG_INFO << "Input string is empty. " << tagInfo << " Using default value: " << defaultValue;
            return defaultValue;
        }
        try {
            size_t idx = 0;
            int value = std::stoi(str, &idx);
            if (idx != str.length()) {
                LOG_WARNING << "Partial conversion: '" << str << "' -> " << value << ", unparsed: '" << str.substr(idx)
                            << "'. " << tagInfo;
            }
            return value;
        } catch (const std::invalid_argument &e) {
            LOG_ERROR << "Invalid argument: cannot convert '" << str << "' to int. " << tagInfo
                      << " Using default value: " << defaultValue;
        } catch (const std::out_of_range &e) {
            LOG_ERROR << "Out of range: cannot convert '" << str << "' to int. " << tagInfo
                      << " Using default value: " << defaultValue;
        } catch (...) {
            LOG_ERROR << "Unknown exception when converting '" << str << "' to int. " << tagInfo;
        }
        return defaultValue;
    }

    std::vector<size_t> SplitToInt(const std::string &inputString, const std::string &delimiter) {
        auto str_vec = Split(inputString, delimiter);
        std::vector<size_t> int_vec;
        for (const std::string &s : str_vec) {
            uint64_t val = Str2Int(s.c_str(), 0, nullptr);
            int_vec.push_back(val);
        }
        return int_vec;
    }

    std::vector<uint64_t>
    Str2IntForVector(const std::vector<std::string> &strVec, const int &defaultValue, const char *tag) {
        std::vector<uint64_t> IntVec;
        IntVec.reserve(strVec.size());
        for (const auto &strEle : strVec) {
            uint64_t val = Str2Int(strEle.c_str(), defaultValue, tag);
            IntVec.push_back(static_cast<uint64_t>(val));
        }
        return IntVec;
    }

    bool IsValueInGoal(const char *varName, const uint64_t &query) {
        const std::string vvEnvVar = GetEnvVar(varName); // 5,6,7,8
        LOG_DEBUG << "IsValueInGoal: " << vvEnvVar << " for " << varName;
        if (vvEnvVar.empty()) {
            return true;
        }
        const std::vector<std::string> vvString = Split(vvEnvVar, ",");
        if (vvString.empty()) {
            return false;
        }
        std::vector<uint64_t> vvInt = Str2IntForVector(vvString, 0, varName);
        if (vvInt.empty()) {
            return false;
        }
        return std::find(vvInt.begin(), vvInt.end(), query) != vvInt.end();
    }

    bool IsValueInGoal(const char *varName, const std::string &query) {
        const std::string vvEnvVar = GetEnvVar(varName); // "L0,L1,L2"
        LOG_DEBUG << "IsValueInGoal: " << vvEnvVar << " for " << varName;
        if (vvEnvVar.empty()) {
            return true;
        }
        const std::vector<std::string> vvString = Split(vvEnvVar, ",");
        if (vvString.empty()) {
            return false;
        }
        return std::find(vvString.begin(), vvString.end(), query) != vvString.end();
    }

    bool IsPrefix(const std::string &str, const std::string &prefix) {
        return str.compare(0, prefix.length(), prefix) == 0;
    }

    bool IsSuffix(const std::string &str, const std::string &suffix) {
        if (str.length() < suffix.length()) {
            return false;
        }
        return str.compare(str.length() - suffix.length(), suffix.length(), suffix) == 0;
    }

    std::string ToLower(const std::string &input) {
        std::string result = input;
        for (char &c : result) {
            c = std::tolower(c);
        }
        return result;
    }

    bool IsStringLengthSafety(const std::string &ss) {
        return (ss.size() <= MAX_LENGTH) && (ss.size() > 0);
    }

    bool IsStringLengthSafety(const std::vector<std::string> &vec) {
        for (const auto &s : vec) {
            if (!IsStringLengthSafety(s)) {
                return false;
            }
        }
        return true;
    }

    ordered_json Str2Json(const std::string &value) {
        try {
            ordered_json value2dict;
            value2dict = ordered_json::parse(value);
            return value2dict;
        } catch (const ordered_json::parse_error &ex) {
            LOG_ERROR << ex.what() << ". Exception id: " << ex.id << ". Byte position of error: " << ex.byte;
            return ordered_json();
        }
    }

    std::unordered_map<std::string, std::string>
    Str2Map(const std::string &line, const std::string &delimiter, const std::string joint) {
        // line: xxx1=xxx2;xxx3=xxx4;xxx5=xxx6
        std::vector<std::string> pairs = Split(line, delimiter);
        std::unordered_map<std::string, std::string> kvs;
        for (const auto &pair : pairs) {
            size_t pos = pair.find(joint);
            if (pos != std::string::npos) {
                std::string key = pair.substr(0, pos);
                std::string value = pair.substr(pos + 1);
                kvs[key] = value;
            }
        }
        return kvs;
    }

} // namespace StrSpace
