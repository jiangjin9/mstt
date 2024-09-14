/**
 * Copyright 2024 Huawei Technologies Co., Ltd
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
#pragma once

#include <stdint.h>
#include <time.h>
#include <string>

#define LIKELY(x) (__builtin_expect(!!(x), 1))
#define UNLIKELY(x) (__builtin_expect(!!(x), 0))

const mode_t DATA_FILE_AUTHORITY = 0640;
const mode_t DATA_DIR_AUTHORITY = 0750;

inline uint64_t nsec_now()
{
    static const uint64_t S_TO_NS = 1000 * 1000 * 1000;
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return static_cast<uint64_t>(ts.tv_sec * S_TO_NS + ts.tv_nsec);
}

int str_to_i64(const std::string& str, int64_t& num);


struct PathUtils {
    static bool IsFileExist(const std::string &path);
    static bool IsFileWritable(const std::string &path);
    static bool IsDir(const std::string &path);
    static bool CreateDir(const std::string &path);
    static std::string RealPath(const std::string &path);
    static std::string RelativeToAbsPath(const std::string &path);
    static std::string DirName(const std::string &path);
    static bool CreateFile(const std::string &path);
    static bool IsSoftLink(const std::string &path);
    static bool DirPathCheck(const std::string &path);
};
