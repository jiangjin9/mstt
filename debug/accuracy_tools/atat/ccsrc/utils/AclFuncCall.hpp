#pragma once

#include "ThirdParty/ACL/AclApi.hpp"

#define CALL_ACL_API(func, ...) MindStudioDebugger::AscendApi::ACLAPI_##func(__VA_ARGS__)

namespace MindStudioDebugger {
namespace AscendApi {

aclError ACLAPI_aclInit(const char* cfg);
aclError ACLAPI_aclmdlInitDump();
aclError ACLAPI_aclmdlSetDump(const char* cfg);
aclError ACLAPI_aclmdlFinalizeDump();
aclError ACLAPI_acldumpRegCallback(int32_t (* const messageCallback)(const acldumpChunk *, int32_t len), int32_t flag);

}
}