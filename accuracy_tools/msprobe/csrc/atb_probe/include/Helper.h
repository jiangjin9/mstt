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

#ifndef KIT_HELPER_H
#define KIT_HELPER_H

#include <mutex>
#include <string>
#include <unordered_map>

#include "utils/IO.h"
#include "utils/Path.h"

namespace Kit {
    bool IsValidRank(const std::string &filePath);
    bool IsPathInGoal(const std::string &filePath);
    Utility::fs::path GetRankDir(const std::string &filePath);

    class PidTieRank {
    public:
        static void Add(const std::string &filePath);
        static std::string Get(const pid_t &pid);

    private:
        static std::unordered_map<pid_t, std::string> g_pidWithRankMap;
    };

    Types::PathInfo GetPathInfo(const std::string &filePath);
    Utility::fs::path GetNewPathForSave(const Utility::fs::path &original_path, const std::string &subDirName);
    std::vector<std::string> GetColumns(const std::unordered_map<std::string, std::string> &kvMap);
    std::vector<std::string> GetElement(const std::unordered_map<std::string, std::string> &kvMap,
                                        const std::vector<std::string> &columns);

    class DumpJson {
    public:
        DumpJson(const size_t &bufferSize,
                 const std::string &task,
                 const std::string &level,
                 const std::string &framework,
                 const std::string &outputDir);
        void AddTensorDir(const std::string &filePath);
        void UpdateStat(const std::string &nodeName,
                        const std::string &inOut,
                        const std::string &dataName,
                        const Types::TensorStats &stats);
        void Flush(size_t flushThreshold = 0);

    private:
        size_t formalBufferSize;
        size_t formalCurrentSize;
        std::string formalOutputDir;
        Utility::ordered_json formalCache;
        static std::mutex mutex_;
    };

    class DumpJsonManager {
    public:
        static DumpJsonManager &Instance();
        bool IsHas(const std::string &filePath);
        void Create(const std::string &filePath, const Types::ArgsDumpJsonInit &args);
        DumpJson *Get(const std::string &filePath);

    private:
        DumpJsonManager() = default;
        ~DumpJsonManager() = default;
        DumpJsonManager(const DumpJsonManager &) = delete;
        DumpJsonManager &operator=(const DumpJsonManager &) = delete;
        static std::unordered_map<std::string, std::unique_ptr<DumpJson>> g_pidWithDumpJsonMap;
        static std::mutex mutex_;
    };
} // namespace Kit

#endif
