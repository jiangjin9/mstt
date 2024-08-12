#pragma once

#include <stdint.h>
#include <string>

namespace MindStudioDebugger {
namespace  DataTransform {

inline uint64_t UnpackUint64Value_Le(const void* data);
inline uint64_t UnpackUint64Value_Be(const void* data);

inline int64_t SizeToS64(size_t v);
inline std::string U64ToHexString(uint64_t v);


}
}