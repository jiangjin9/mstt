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

#include "atb_probe/include/SaveTensor.h"

#include <string>
#include <unordered_map>
#include <vector>

#include "atb_probe/include/Helper.h"
#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/Exception.h"
#include "utils/IO.h"
#include "utils/Log.h"
#include "utils/Str.h"

namespace TensorSpace {
    const std::unordered_map<std::string, std::string> levelMap = {
        {"L0", "Module"},
        {"L1", "Operation"},
        {"L2", "Kernel"},
    };

    const std::unordered_map<std::string, std::vector<std::string>> levelKeywords = {
        {"Module", {"Operation/before", "Operation/after", "Kernel/before", "Kernel/after"}}, // exclusion item
        {"Operation", {"Operation/before", "Operation/after"}},
        {"Kernel", {"Kernel/before", "Kernel/after"}},
    };

    static std::string BuildQueryFromIds(const std::vector<int64_t> &ids) {
        std::string query = std::to_string(ids[0]);
        for (size_t i = 1; i < ids.size(); ++i) {
            query += "_" + std::to_string(ids[i]);
        }
        return query;
    }

    static bool IsPathInModeGoal(const std::string &filePath, const std::vector<std::string> &keywords) {
        for (const auto &keyword : keywords) {
            if (filePath.find(keyword) == std::string::npos) {
                return false;
            }
        }
        return true;
    }

    static bool IsPathInLevelGoal(const std::string &filePath, const std::vector<std::string> &levels) {
        for (const auto &level : levels) {
            auto it = levelKeywords.find(level);
            const auto &keywords = it->second;
            if (level == "Module") {
                // No excluded keywords in the path.
                bool hasExcluded = false;
                for (const auto &kw : keywords) {
                    if (filePath.find(kw) != std::string::npos) {
                        LOG_DEBUG << "IsPathInLevelGoal of " << level << ": true";
                        hasExcluded = true;
                        break;
                    }
                }
                if (!hasExcluded) {
                    return true;
                }
            } else {
                // Any keyword in the path is acceptable.
                for (const auto &kw : keywords) {
                    if (filePath.find(kw) != std::string::npos) {
                        LOG_DEBUG << "IsPathInLevelGoal of " << level << ": true";
                        return true;
                    }
                }
            }
        }
        return false;
    }

    static bool IsDumpMode(const std::string &label) {
        return StrSpace::IsValueInGoal(Cst::LINK_DATA_MODE, label) ||
               StrSpace::IsValueInGoal(Cst::LINK_DATA_MODE, Cst::MODE_ALL);
    }

    static std::vector<std::string> GetDumpLevel() {
        const std::string levelStr = StrSpace::GetEnvVar(Cst::LINK_DUMP_LEVEL); // "L1"
        if (levelStr.empty()) {
            return {};
        }
        const std::vector<std::string> levelVec = StrSpace::Split(levelStr, ",");
        if (levelVec.empty()) {
            return {};
        }
        std::vector<std::string> res;
        for (const auto &level : levelVec) {
            auto it = levelMap.find(level);
            if (it != levelMap.end()) {
                res.push_back(it->second);
            } else {
                LOG_ERROR << "Unsupported level: " << level;
            }
        }
        return res;
    }

    bool IsOpidMatch(const std::vector<int64_t> &ids, const std::string &opidStr) {
        std::vector<std::string> opidVec = StrSpace::Split(opidStr, ","); // 1_1_1,1_2_3
        std::string query = BuildQueryFromIds(ids);
        for (const auto &indice : opidVec) {
            LOG_DEBUG << "op_id from model: " << query << ", op_id from user: " << indice;
            bool isChildMatch = indice.find('_') != std::string::npos;
            if (isChildMatch) {
                if (StrSpace::IsPrefix(query, indice) &&
                    (query == indice || (query.length() > indice.length() && query[indice.length()] == '_'))) {
                    return true;
                }
            } else {
                if (indice == query) {
                    return true;
                }
            }
        }
        return false;
    }

    bool IsOpNameMatch(const std::string &optype, const std::string &opNameStr) {
        std::vector<std::string> opNameVec = StrSpace::Split(opNameStr, ",");
        std::string lowerCaseOptype = StrSpace::ToLower(optype);
        for (const auto &indice : opNameVec) {
            LOG_DEBUG << "op_name from model: " << lowerCaseOptype << ", op_name from user: " << indice;
            if (StrSpace::IsPrefix(lowerCaseOptype, indice)) {
                return true;
            }
        }
        return false;
    }

    bool IsExpectedTensor(const Types::TensorInfo &inputFile) {
        LOG_DEBUG << "Check filePath: " << inputFile.filePath;
        bool modeFlag =
            (IsDumpMode(Cst::MODE_INPUT) && IsPathInModeGoal(inputFile.filePath, {Cst::BEFORE, Cst::INTENSOR})) ||
            (IsDumpMode(Cst::MODE_OUTPUT) && IsPathInModeGoal(inputFile.filePath, {Cst::AFTER, Cst::OUTTENSOR}));
        bool levelFlag = IsPathInLevelGoal(inputFile.filePath, GetDumpLevel());
        bool rankFlag = Kit::IsValidRank(inputFile.filePath);
        bool dataSizeFlag = (inputFile.dataSize <= Utility::SafePath::SIZE_10G) && (inputFile.dataSize > 0);
        bool hostDataFlag = (inputFile.hostData != nullptr);
        bool headLengthFlag = StrSpace::IsStringLengthSafety({inputFile.format, inputFile.dtype, inputFile.dims});
        bool flag = modeFlag && levelFlag && rankFlag && dataSizeFlag && hostDataFlag && headLengthFlag;
        LOG_DEBUG << "IsExpectedTensor: " << flag;
        return flag;
    }

    void Save(const Types::TensorInfo &inputFile) {
        Utility::fs::path newPath =
            Kit::GetNewPathForSave(inputFile.filePath, Cst::SUBDIRNAME_DUMP_TENSOR).replace_extension(".npy");
        Utility::SafePath::MakeParentDir(newPath);
        std::vector<size_t> shapeVec = StrSpace::SplitToInt(inputFile.dims, ",");
        Utility::SaveNpy(inputFile.dtype, shapeVec, inputFile.hostData, inputFile.dataSize, newPath);
    }
} // namespace TensorSpace
