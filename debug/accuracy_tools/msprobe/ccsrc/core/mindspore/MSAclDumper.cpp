
#include <stdlib.h>

#include "base/ErrorInfos.hpp"
#include "base/DebuggerConfig.hpp"
#include "base/Environment.hpp"
#include "core/AclDumper.hpp"
#include "MSAclDumper.hpp"

namespace MindStudioDebugger {

void MSAclDumper::OnStepBegin(uint32_t device, uint32_t curStep, ExtArgs& args)
{
    DEBUG_FUNC_TRACE();
    if (!PrecisionDebugger::GetInstance().IsEnable()) {
        return;
    }
    const bool& isKbk = ParseMindSporeHookArgsWithDef<bool>(args, MindStudioExtensionArgs::IS_KBK);
    if (isKbk) {
        /* acldump只用于非kbk场景 */
        return;
    }

    int32_t rank = Environment::GetRankID();
    if (rank < 0) {
        rank = static_cast<int32_t>(device);
    }

    AclDumper::GetInstance().SetDump(rank, curStep, args);
    return;
}

void MSAclDumper::OnStepEnd(ExtArgs& args)
{
    DEBUG_FUNC_TRACE();
    AclDumper::GetInstance().FinalizeDump(args);
}

__attribute__((constructor)) void RegisterMSAclDumper()
{
    MSAclDumper::GetInstance().Register();
}

}