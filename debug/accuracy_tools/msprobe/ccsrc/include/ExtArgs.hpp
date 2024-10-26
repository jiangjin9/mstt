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