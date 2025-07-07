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

#include "utils/Path.h"

#include <regex>
#include <string>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>

#include "utils/Constant.h"
#include "utils/Exception.h"
#include "utils/Log.h"
#include "utils/Str.h"

namespace Utility {
    const int BYTE_TO_MB_SHIFT = 20;

    static int GetFreeSpace(const std::string &path, uint64_t *freeSpace) {
        struct statvfs diskInfo;
        if (statvfs(path.c_str(), &diskInfo) == -1) {
            LOG_ERROR << "statvfs() error: " << errno;
            return 1;
        }
        *freeSpace = diskInfo.f_bavail * diskInfo.f_bsize;
        return 0;
    }

    SafePath::SafePath(
        std::string path, PathType pathType, Mode mode, uint64_t sizeLimit, std::string suffix, int maxDepth)
        : formalPath(path), formalPathType(pathType), formalMode(mode), formalSizeLimit(sizeLimit),
          formalSuffix(suffix), formalMaxDirDepth(maxDepth) {
    }

    std::string SafePath::Check(bool pathExist, SoftLinkLevel linkLevel) {
        formalPath = fs::absolute(fs::path(formalPath)).string();
        CheckSpecialChars();
        CheckPathLength();
        if (formalMode == Mode::WRITE && !pathExist) {
            std::string parent = fs::absolute(fs::path(formalPath).parent_path()).string();
            CheckExists(parent); // The current directory doesn't exist, but the parent directory does.
            parent = CheckSoftLink(parent, linkLevel);
            EnsureDirectory(parent);
            CheckPermissions(parent);
        } else {
            CheckExists(formalPath);
            formalPath = CheckSoftLink(formalPath, linkLevel);
            if (formalPathType == PathType::FILE) {
                EnsureFile(formalPath);
                CheckFileSuffix();
                CheckFileSize();
            } else if (formalPathType == PathType::DIRECTORY) {
                EnsureDirectory(formalPath);
                CheckDirectorySize();
            }
            CheckPermissions(formalPath);
        }
        if (formalPathType == PathType::DIRECTORY && !StrSpace::IsSuffix(formalPath, "/")) {
            formalPath += "/";
        }
        return formalPath;
    }

    void SafePath::CheckExists(const std::string &p) const {
        if (!fs::exists(p)) {
            throw MsprobeException("Path not found: " + p);
        }
    }

    void SafePath::EnsureDirectory(const std::string &p) const {
        if (!fs::is_directory(p)) {
            throw MsprobeException("Path is not a directory: " + p);
        }
    }

    void SafePath::EnsureFile(const std::string &p) const {
        if (!fs::is_regular_file(p)) {
            throw MsprobeException("Path is not a file: " + p);
        }
    }

    std::string SafePath::CheckSoftLink(const std::string &p, SoftLinkLevel level) const {
        if (!fs::is_symlink(p))
            return p;
        std::string realPath = fs::read_symlink(p).string();
        switch (level) {
            case SoftLinkLevel::STRICT:
                throw MsprobeException("Symlinks are prohibited: " + p);
            case SoftLinkLevel::WARNING:
                LOG_WARNING << "Symlink detected: " << p << " -> " << realPath;
                break;
            case SoftLinkLevel::IGNORE:
                break;
        }
        return realPath;
    }

    void SafePath::CheckPermissions(const std::string &p) const {
        struct stat statbuf{};
        if (stat(p.c_str(), &statbuf) != 0) {
            throw MsprobeException("Cannot stat path: " + p);
        }
        uid_t uid = geteuid();
        if (statbuf.st_uid != uid && statbuf.st_uid != 0) {
            throw MsprobeException("Path must be owned by current user or root: " + p);
        }
        mode_t perm = statbuf.st_mode;
        if ((perm & S_IWGRP) || (perm & S_IWOTH)) {
            throw MsprobeException("Path writable by group/others: " + p);
        }
        if (formalMode == Mode::READ && !(perm & S_IRUSR)) {
            throw MsprobeException("No read permission: " + p);
        }
        if (formalMode == Mode::WRITE && !(perm & S_IWUSR)) {
            throw MsprobeException("No write permission: " + p);
        }
        if (formalMode == Mode::EXECUTE && !(perm & S_IXUSR)) {
            throw MsprobeException("No execute permission: " + p);
        }
    }

    void SafePath::CheckSpecialChars() const {
        std::regex valid(SPECIAL_CHAR_WHITE_LIST);
        if (!std::regex_match(formalPath, valid)) {
            throw MsprobeException("Path contains invalid characters: " + formalPath);
        }
    }

    void SafePath::CheckPathLength() const {
        if (formalPath.length() > MAX_PATH_LENGTH) {
            throw MsprobeException("Path length exceeds limit: " + std::to_string(formalPath.length()));
        }
        int depth = 0;
        for (const auto &part : fs::path(formalPath)) {
            if (++depth > formalMaxDirDepth) {
                throw MsprobeException("Exceeded max directory depth: " + std::to_string(formalMaxDirDepth));
            }
            if (part.string().length() > MAX_LAST_NAME_LENGTH) {
                throw MsprobeException("Directory entry too long: " + part.string());
            }
        }
    }

    void SafePath::CheckFileSuffix() const {
        if (!formalSuffix.empty() && !StrSpace::IsSuffix(formalPath, formalSuffix)) {
            throw MsprobeException("File does not have expected suffix: " + formalSuffix);
        }
    }

    void SafePath::CheckFileSize() const {
        if (formalSizeLimit > 0 && fs::file_size(formalPath) > static_cast<uint64_t>(formalSizeLimit)) {
            throw MsprobeException("File size exceeds limit.");
        }
    }

    void SafePath::CheckDirectorySize() const {
        if (formalSizeLimit <= 0)
            return;
        uint64_t totalSize = 0;
        for (const auto &entry : fs::recursive_directory_iterator(formalPath)) {
            if (fs::is_regular_file(entry)) {
                totalSize += fs::file_size(entry);
            }
        }
        if (totalSize > static_cast<uint64_t>(formalSizeLimit)) {
            throw MsprobeException("Directory size exceeds limit.");
        }
    }

    bool SafePath::IsDiskSpaceValid(const std::string &path, const uint64_t &dataSize) {
        uint64_t freeSpace = 0;
        int ret = GetFreeSpace(path, &freeSpace);
        if (ret == 0) {
            if (freeSpace <= SafePath::SIZE_2G || freeSpace < dataSize * BYTE_TO_MB_SHIFT) {
                LOG_ERROR << "Disk space is not enough, it's must more than 2G. Now free size(MB): "
                          << (freeSpace >> BYTE_TO_MB_SHIFT);
                return false;
            }
        } else {
            LOG_ERROR << "Failed to get disk space for path: " << path;
            return false;
        }
        return true;
    }

    void SafePath::ChangePermission(const fs::path &path, const fs::perms &permission) {
        if (!fs::exists(path) || fs::is_symlink(path)) {
            return;
        }
        try {
            fs::permissions(path, permission, fs::perm_options::replace);
        } catch (const fs::filesystem_error &e) {
            throw MsprobeException("Failed to set permissions for " + path.string() + ": " + e.what());
        }
    }

    void SafePath::MakeParentDir(const fs::path &path) {
        fs::path parentPath = path.parent_path();
        if (!fs::exists(parentPath)) {
            int depth = 0;
            for (const auto &part : parentPath) {
                if (!part.empty()) {
                    ++depth;
                }
            }
            if (depth > MAX_DIR_DEPTH) {
                throw MsprobeException("Exceeded max directory depth: " + std::to_string(MAX_DIR_DEPTH));
            }
            fs::create_directories(parentPath);
        }
        SafePath::ChangePermission(parentPath, SafePath::PERM_750);
    }

    fs::path GetMsprobeDir() {
        std::string pathEnvVar = StrSpace::GetEnvVar(Cst::LINK_DUMP_PATH);
        if (!pathEnvVar.empty()) {
            return pathEnvVar;
        } else {
            throw MsprobeException("Dump dir has not been set.");
        }
    }

} // namespace Utility
