#include <iostream>
#include <sstream>
#include <algorithm>
//#include <endian.h>

#include "DataTransform.hpp"

namespace MindStudioDebugger {
namespace  DataTransform {

inline uint64_t UnpackUint64Value_Le(const void* data)
{
    return le64toh(*reinterpret_cast<const uint64_t *>(data));
}

inline uint64_t UnpackUint64Value_Be(const void* data)
{
    return be64toh(*reinterpret_cast<const uint64_t *>(data));
}

inline int64_t SizeToS64(size_t v) {
    if (v > static_cast<size_t>(INT64_MAX)) {
        throw std::runtime_error("Value " + std::to_string(v) + "exceeds the maximum value of int64.");
    }
    return static_cast<int64_t>(v);
}

inline std::string U64ToHexString(uint64_t v) {
    std::stringstream ss;
    ss << "0x" << std::hex << std::uppercase << v;
    return std::move(ss.str());
}



}
}