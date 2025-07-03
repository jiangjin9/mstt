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

#ifndef CONST_H
#define CONST_H

#include <string>

namespace Cst {
    inline const size_t BUFFER_SIZE = 1024 * 1024; // 1MB
    inline const uint8_t INDENT_WIDTH = 4;
    inline const uint8_t ARGS_LEN_2 = 2;
    inline const uint8_t ARGS_LEN_3 = 3;
    inline const uint8_t ARGS_LEN_5 = 5;

    inline const char *LINK_LOG_LEVEL = "LINK_LOG_LEVEL";
    inline const char *LINK_DUMP_PATH = "LINK_DUMP_PATH";
    inline const char *LINK_STEP = "LINK_STEP";
    inline const char *LINK_RANK = "LINK_RANK";
    inline const char *LINK_SAVE_TENSOR_IDS = "LINK_SAVE_TENSOR_IDS";
    inline const char *LINK_SAVE_TENSOR_RUNNER = "LINK_SAVE_TENSOR_RUNNER";
    inline const char *LINK_SAVE_TILING = "LINK_SAVE_TILING";
    inline const char *LINK_SAVE_CPU_PROFILING = "LINK_SAVE_CPU_PROFILING";
    inline const char *LINK_SAVE_KERNEL_INFO = "LINK_SAVE_KERNEL_INFO";
    inline const char *LINK_SAVE_OP_INFO = "LINK_SAVE_OP_INFO";
    inline const char *LINK_SAVE_PARAM = "LINK_SAVE_PARAM";
    inline const char *LINK_DUMP_TASK = "LINK_DUMP_TASK";
    inline const char *LINK_SUMMARY_MODE = "LINK_SUMMARY_MODE";
    inline const char *LINK_BUFFER_SIZE = "LINK_BUFFER_SIZE";
    inline const char *LINK_DATA_MODE = "LINK_DATA_MODE";
    inline const char *LINK_DUMP_LEVEL = "LINK_DUMP_LEVEL";
    inline const char *LINK_STOP = "LINK_STOP";

    const std::string SUBDIRNAME_DUMP_TENSOR = "dump_tensor_data";
    const std::string SUBDIRNAME_TILING = "dump_tiling_data";
    const std::string TASK_STAT = "statistics";
    const std::string TASK_TENSOR = "tensor";
    const std::string TASK_OVERFLOW = "overflow";
    const std::string INTENSOR = "intensor";
    const std::string OUTTENSOR = "outtensor";
    const std::string BEFORE = "before";
    const std::string AFTER = "after";
    const std::string MODE_INPUT = "input";
    const std::string MODE_OUTPUT = "output";
    const std::string MODE_ALL = "all";
    const std::string SUMMARY_MD5 = "md5";
    const std::string FRAMEWORK_MINDIELLM = "MindIE_LLM";
} // namespace Cst

#endif
