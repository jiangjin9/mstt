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

#ifndef SAFE_PATH_H
#define SAFE_PATH_H

#include <filesystem>
#include <string>

namespace Utility {
    namespace fs = std::filesystem;

    class SafePath {
    public:
        static inline fs::perms PERM_750 = fs::perms::owner_all | fs::perms::group_read | fs::perms::group_exec;
        static inline fs::perms PERM_640 = fs::perms::owner_read | fs::perms::owner_write | fs::perms::group_read;
        static constexpr size_t SIZE_2G = 2ULL * 1024 * 1024 * 1024;
        static constexpr size_t SIZE_10G = 10ULL * 1024 * 1024 * 1024;
        static constexpr size_t SIZE_30G = 30ULL * 1024 * 1024 * 1024;

        static constexpr int MAX_PATH_LENGTH = 4096;
        static constexpr int MAX_DIR_DEPTH = 32;
        static constexpr int MAX_LAST_NAME_LENGTH = 255;
        static inline const std::string SPECIAL_CHAR_WHITE_LIST = "^[a-zA-Z0-9_./-]+$";

        enum class PathType { FILE, DIRECTORY };
        enum class Mode { READ, WRITE, EXECUTE };
        enum class SoftLinkLevel { IGNORE, WARNING, STRICT };

    public:
        static bool IsDiskSpaceValid(const std::string &path, const uint64_t &dataSize);
        static void ChangePermission(const fs::path &path, const fs::perms &permission);
        static void MakeParentDir(const fs::path &path);
        SafePath(std::string path,
                 PathType pathType,
                 Mode mode,
                 uint64_t sizeLimit = 0,
                 std::string suffix = "",
                 int maxDepth = MAX_DIR_DEPTH);
        std::string Check(bool pathExist = true, SoftLinkLevel linkLevel = SoftLinkLevel::STRICT);

    private:
        std::string formalPath;
        PathType formalPathType;
        Mode formalMode;
        int formalSizeLimit;
        std::string formalSuffix;
        int formalMaxDirDepth;

        void CheckExists(const std::string &p) const;
        void EnsureDirectory(const std::string &p) const;
        void EnsureFile(const std::string &p) const;
        std::string CheckSoftLink(const std::string &p, SoftLinkLevel level) const;
        void CheckPermissions(const std::string &p) const;
        void CheckSpecialChars() const;
        void CheckPathLength() const;
        void CheckFileSuffix() const;
        void CheckFileSize() const;
        void CheckDirectorySize() const;
    };

    fs::path GetMsprobeDir();
} // namespace Utility

#endif
