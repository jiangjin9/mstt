/*
 * Copyright (C) 2024-2024. Huawei Technologies Co., Ltd. All rights reserved.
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

#include <map>

namespace MindStudioDebugger {

enum class MindStudioExtensionArgs {
    ALL_KERNEL_NAMES = 0,         /* const std::vector<std::string> */
    IS_KBK = 1,                   /* bool */
    SET_DUMP_KERNEL_NAMES = 2,    /* const std::vector<std::string> */

    /* Add before this line */
    ARG_MAX,
};

using ExtArgs = std::map<MindStudioExtensionArgs, const void*>;

template <typename T>
void AddExtArg(ExtArgs& args, MindStudioExtensionArgs id, const T& value)
{
    args[id] = reinterpret_cast<const void*>(&value);
}

template <typename T>
const T& ParseMindSporeHookArgsWithDef(ExtArgs& args, MindStudioExtensionArgs id)
{
    const static T defValue{};
    auto it = args.find(id);
    if (it == args.end()) {
        return defValue;
    }

    return *(reinterpret_cast<const T*>(it->second));
}

}