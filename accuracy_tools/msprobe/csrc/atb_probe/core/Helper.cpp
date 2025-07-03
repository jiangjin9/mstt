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

#include "atb_probe/include/Helper.h"

#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

#include "utils/Constant.h"
#include "utils/Exception.h"
#include "utils/IO.h"
#include "utils/Log.h"
#include "utils/Path.h"
#include "utils/Str.h"

namespace Kit {
    inline const uint8_t STEP_LOCATION = 2;

    static std::string ExtractStepFromFilePath(const std::string &filePath) {
        // filePath: 3_2035814/5/2_PositionalEmbeddingGather/xxxxxxxx
        std::vector<std::string> dirVec = StrSpace::Split(filePath, "/");
        if (dirVec.size() >= STEP_LOCATION) {
            return dirVec[1];
        } else {
            LOG_ERROR << "Invalid file path: " << filePath;
            return "";
        }
    }

    static bool IsValidStep(const std::string &filePath) {
        std::string step = ExtractStepFromFilePath(filePath);
        return StrSpace::IsValueInGoal(Cst::LINK_STEP, step);
    }

    static std::string ExtractRankFromFilePath(const std::string &filePath) {
        // filePath: 3_2035814/5/2_PositionalEmbeddingGather/xxxxxxxx
        size_t pos = filePath.find('_');
        if (pos != std::string::npos) {
            return filePath.substr(0, pos);
        } else {
            LOG_ERROR << "Invalid file path: " << filePath;
            return "";
        }
    }

    static std::string GetNodeName(const std::vector<std::string> &dirVec) {
        std::vector<std::string> nameVec;
        for (size_t i = STEP_LOCATION; i < dirVec.size(); ++i) {
            if (dirVec[i] == Cst::BEFORE || dirVec[i] == Cst::AFTER)
                break;
            nameVec.push_back(dirVec[i]);
        }
        return StrSpace::Join(nameVec, "/");
    }

    bool IsValidRank(const std::string &filePath) {
        std::string rank = ExtractRankFromFilePath(filePath);
        return StrSpace::IsValueInGoal(Cst::LINK_RANK, rank);
    }

    bool IsPathInGoal(const std::string &filePath) {
        return IsValidStep(filePath) && IsValidRank(filePath);
    }

    Utility::fs::path GetRankDir(const std::string &filePath) {
        // filePath: 3_2035814/5/2_PositionalEmbeddingGather/before/intensor0.bin
        Utility::fs::path newPath;
        newPath /= "step" + ExtractStepFromFilePath(filePath);
        newPath /= "rank" + ExtractRankFromFilePath(filePath);
        return Utility::GetMsprobeDir() / newPath;
    }

    std::unordered_map<pid_t, std::string> PidTieRank::g_pidWithRankMap;

    void PidTieRank::Add(const std::string &filePath) {
        // filePath: 3_2035814/5/2_PositionalEmbeddingGather/xxxxxxxx
        std::string rank = ExtractRankFromFilePath(filePath);
        pid_t pid = getpid();
        auto it = g_pidWithRankMap.find(pid);
        if (it == g_pidWithRankMap.end()) {
            g_pidWithRankMap[pid] = rank;
        } else {
            if (it->second != rank) {
                LOG_WARNING << "The PID: " << pid << " is already associated with a different rank. "
                            << "Existing rank: " << it->second << ", New rank: " << rank;
            }
        }
    }

    std::string PidTieRank::Get(const pid_t &pid) {
        if (g_pidWithRankMap.find(pid) != g_pidWithRankMap.end()) {
            return g_pidWithRankMap[pid];
        } else {
            LOG_ERROR << "No association between PID and Rank has been established.";
            return "";
        }
    }

    Types::PathInfo GetPathInfo(const std::string &filePath) {
        Types::PathInfo res;
        std::vector<std::string> dirVec = StrSpace::Split(filePath, "/");

        for (size_t i = 0; i < dirVec.size(); ++i) {
            const std::string &part = dirVec[i];
            if (part != Cst::BEFORE && part != Cst::AFTER) {
                continue;
            }
            res.nodeName = (i > 0) ? GetNodeName(dirVec) : "";
            if (i + 1 >= dirVec.size()) {
                LOG_ERROR << "Missing file after '" << part << "' in path: " << filePath;
                break;
            }
            std::string fileName = dirVec[i + 1];
            std::vector<std::string> fileVec = StrSpace::Split(fileName, ".");
            const std::string argName = (fileVec.size() == Cst::ARGS_LEN_2) ? fileVec[0] : "";
            if (argName.find(Cst::INTENSOR) != std::string::npos) {
                res.inOut = "input_args";
            } else if (argName.find(Cst::OUTTENSOR) != std::string::npos) {
                res.inOut = "output_args";
            } else {
                LOG_ERROR << "Unknown tensor direction in file name: " << filePath;
            }
            res.argsName = argName;
            return res;
        }
        LOG_ERROR << "Invalid file path: " << filePath;
        return Types::PathInfo{"", "", ""};
    }

    Utility::fs::path GetNewPathForSave(const Utility::fs::path &originalPath, const std::string &subDirName) {
        // originalPath: 3_2035814/5/2_PositionalEmbeddingGather/xxxxxxxx
        auto iter = originalPath.begin();
        std::string rankStr = iter->string();                    // 3_2035814
        std::string rank = rankStr.substr(0, rankStr.find('_')); // extract 3 as rank
        ++iter;
        std::string step = iter->string(); // 5
        ++iter;
        Utility::fs::path newPath;
        newPath /= "step" + step;
        newPath /= "rank" + rank;
        newPath /= subDirName;
        while (iter != originalPath.end()) {
            newPath /= *iter;
            ++iter;
        }
        return Utility::GetMsprobeDir() / newPath;
    }

    std::vector<std::string> GetColumns(const std::unordered_map<std::string, std::string> &kvMap) {
        std::vector<std::string> columns;
        for (const auto &pair : kvMap) {
            columns.push_back(pair.first);
        }
        return columns;
    }

    std::vector<std::string> GetElement(const std::unordered_map<std::string, std::string> &kvMap,
                                        const std::vector<std::string> &columns) {
        std::vector<std::string> formattedLine;
        for (const auto &column : columns) {
            auto it = kvMap.find(column);
            if (it != kvMap.end()) {
                formattedLine.push_back(it->second);
            } else {
                formattedLine.push_back("");
            }
        }
        return formattedLine;
    }

    std::mutex DumpJson::mutex_;

    DumpJson::DumpJson(const size_t &bufferSize,
                       const std::string &task,
                       const std::string &level,
                       const std::string &framework,
                       const std::string &outputDir)
        : formalBufferSize(bufferSize), formalCurrentSize(0), formalOutputDir(outputDir) {
        formalCache["task"] = task;
        formalCache["level"] = level;
        formalCache["framework"] = framework;
        formalCache["dump_data_dir"] = "";
        formalCache["data"] = nlohmann::json::object();
    }

    void DumpJson::AddTensorDir(const std::string &filePath) {
        auto it = formalCache.find("dump_data_dir");
        if (it == formalCache.end() || !it.value().is_string() || it.value().get<std::string>().empty()) {
            std::string tensorDir = Kit::GetRankDir(filePath) / Cst::SUBDIRNAME_DUMP_TENSOR;
            formalCache["dump_data_dir"] = tensorDir;
        }
    }

    void DumpJson::UpdateStat(const std::string &nodeName,
                              const std::string &inOut,
                              const std::string &dataName,
                              const Types::TensorStats &stats) {
        Utility::ordered_json statJson = {
            {"data_name", dataName},
            {"type", stats.type},
            {"dtype", stats.dtype},
            {"shape", stats.shape},
            {"Max", stats.max},
            {"Min", stats.min},
            {"Mean", stats.mean},
            {"Norm", stats.norm},
        };
        if (!stats.crc32.empty()) {
            statJson["crc32"] = stats.crc32;
        }

        std::lock_guard<std::mutex> lock(mutex_);
        if (!formalCache["data"].contains(nodeName)) {
            formalCache["data"][nodeName] = Utility::json::object();
        }
        if (!formalCache["data"][nodeName].contains(inOut)) {
            formalCache["data"][nodeName][inOut] = Utility::json::array();
        }
        formalCurrentSize += statJson.dump().size();
        formalCache["data"][nodeName][inOut].emplace_back(std::move(statJson));
        Flush(formalBufferSize);
    }

    void DumpJson::Flush(size_t flushThreshold) {
        if (formalCurrentSize > flushThreshold) {
            std::string dumpJsonPath = formalOutputDir + "/dump.json";
            Utility::SafePath::MakeParentDir(dumpJsonPath);
            Utility::SaveJson(formalCache, dumpJsonPath, std::ios_base::out);
            formalCurrentSize = 0;
        }
    }

    DumpJsonManager &DumpJsonManager::Instance() {
        static DumpJsonManager instance;
        return instance;
    }

    std::unordered_map<std::string, std::unique_ptr<DumpJson>> DumpJsonManager::g_pidWithDumpJsonMap;
    std::mutex DumpJsonManager::mutex_;

    bool DumpJsonManager::IsHas(const std::string &filePath) {
        std::lock_guard<std::mutex> lock(mutex_);
        std::string key;
        key += "step" + ExtractStepFromFilePath(filePath);
        key += "rank" + ExtractStepFromFilePath(filePath);
        LOG_DEBUG << "DumpJson for StepRank " << key;
        return g_pidWithDumpJsonMap.find(key) != g_pidWithDumpJsonMap.end();
    }

    void DumpJsonManager::Create(const std::string &filePath, const Types::ArgsDumpJsonInit &args) {
        std::lock_guard<std::mutex> lock(mutex_);
        std::string key;
        key += "step" + ExtractStepFromFilePath(filePath);
        key += "rank" + ExtractStepFromFilePath(filePath);
        if (g_pidWithDumpJsonMap.find(key) == g_pidWithDumpJsonMap.end()) {
            g_pidWithDumpJsonMap[key] =
                std::make_unique<DumpJson>(args.bufferSize, args.task, args.level, args.framework, args.outputDir);
        } else {
            LOG_WARNING << "DumpJson for StepRank " << key << " already exists.";
        }
    }

    DumpJson *DumpJsonManager::Get(const std::string &filePath) {
        std::lock_guard<std::mutex> lock(mutex_);
        std::string key;
        key += "step" + ExtractStepFromFilePath(filePath);
        key += "rank" + ExtractStepFromFilePath(filePath);
        auto it = g_pidWithDumpJsonMap.find(key);
        return (it != g_pidWithDumpJsonMap.end()) ? it->second.get() : nullptr;
    }

} // namespace Kit
