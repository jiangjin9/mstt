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

#include "common/Toolkit.h"

#include <cstdint>
#include <fstream>
#include <regex>
#include <string>

#include "utils/Constant.h"
#include "utils/IO.h"
#include "utils/Log.h"
#include "utils/Str.h"

namespace Kit {
    inline const uint16_t maxLines = 50000;
    inline const std::regex MALICIOUS_CSV_PATTERN(R"(^[＋－＝％＠\+\-=%@]|;[＋－＝％＠\+\-=%@])");

    void SetLogLevel() {
        static std::once_flag flag;
        std::call_once(flag, []() {
            const std::string logLevel = StrSpace::GetEnvVar(Cst::LINK_LOG_LEVEL);
            uint8_t defaultValue = static_cast<uint8_t>(Utility::Log::LogLevel::INFO);
            Utility::Log::GetInstance().SetLogLevel(
                StrSpace::Str2Int(logLevel.c_str(), defaultValue, Cst::LINK_LOG_LEVEL));
        });
    }

    bool IsValidKeys(const std::vector<std::string> &keys, const Utility::ordered_json &json) {
        bool allValid = true;
        for (const auto &key : keys) {
            if (json.find(key) == json.end()) {
                LOG_ERROR << "Found invalid key: " << key;
                allValid = false;
            }
        }
        return allValid;
    }

    uint16_t GetLineNum(const std::string &filePath) {
        std::ifstream inFile(filePath);
        if (!inFile.is_open()) {
            LOG_ERROR << "Failed to open file for reading: " << filePath;
            return 0;
        }
        std::string line;
        uint16_t lineCount = 0;
        while (std::getline(inFile, line) && lineCount < maxLines) {
            ++lineCount;
        }
        if (lineCount >= maxLines) {
            LOG_WARNING << "Contents in file [" << filePath << "] reached the maximum size of " << maxLines
                        << " lines.";
        }
        return lineCount;
    }

    bool IsSpecialCharInjected(const std::string &value) {
        if (value.empty()) {
            return false;
        }
        if (std::regex_search(value, MALICIOUS_CSV_PATTERN)) {
            LOG_ERROR << "Found malicious characters in value: " << value << ". Cannot write file!";
            return true;
        }
        return false;
    }
} // namespace Kit
