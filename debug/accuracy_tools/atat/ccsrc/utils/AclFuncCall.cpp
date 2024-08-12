#include <stdexcept>
#include <exception>
#include "AclFuncCall.hpp"

namespace MindStudioDebugger {
namespace AscendApi {

aclError ACLAPI_aclInit(const char* cfg)
{
    if (aclInit == nullptr) {
        throw std::runtime_error("API aclInit does not have a definition.");
    }
    return aclInit(cfg);
}

aclError ACLAPI_aclmdlInitDump()
{
    if (aclmdlInitDump == nullptr) {
        throw std::runtime_error("API aclmdlInitDump does not have a definition.");
    }
    return aclmdlInitDump();
}

aclError ACLAPI_aclmdlSetDump(const char* cfg)
{
    if (aclmdlSetDump == nullptr) {
        throw std::runtime_error("API aclmdlSetDump does not have a definition.");
    }
    return aclmdlSetDump(cfg);
}

aclError ACLAPI_aclmdlFinalizeDump()
{
    if (aclmdlFinalizeDump == nullptr) {
        throw std::runtime_error("API aclmdlFinalizeDump does not have a definition.");
    }
    return aclmdlFinalizeDump();
}

aclError ACLAPI_acldumpRegCallback(int32_t (* const messageCallback)(const acldumpChunk *, int32_t len), int32_t flag)
{
    if (acldumpRegCallback == nullptr) {
        throw std::runtime_error("API acldumpRegCallback does not have a definition.");
    }
    return acldumpRegCallback(messageCallback, flag);
}

}
}