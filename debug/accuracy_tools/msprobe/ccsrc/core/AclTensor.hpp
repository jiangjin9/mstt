#pragma once

#include <string>
#include <vector>

#include "include/ErrorCode.hpp"
#include "proto/AclDumpMsg.pb.h"
#include "utils/DataUtils.hpp"

namespace MindStudioDebugger {

using AclShape = DataUtils::TensorShape;
using AclDtype = DataUtils::DataType;
using AclFormat = DataUtils::TensorFormat;

constexpr uint8_t kDim1 = 1;
constexpr uint8_t kDim2 = 2;
constexpr uint8_t kDim3 = 3;
constexpr uint8_t kDim4 = 4;
constexpr uint8_t kDim5 = 5;
constexpr uint8_t kDim6 = 6;

struct AclTensorInfo {
    std::string dumpPath;
    const uint8_t* aclData;
    AclDtype dtype;
    AclFormat deviceFmt;
    AclFormat hostFmt;
    AclShape deviceShape;
    AclShape hostShape;
    size_t dataSize;
    int32_t subFormat;
    std::string inout;
    uint32_t slot;
    bool dumpOriginData;
    std::vector<uint8_t> transBuf;

    std::string ToString() const {
        return "AclTensor(path=" + dumpPath + ",dtype=" + std::to_string(dtype) + ",inout=" + inout + ")";
    }
};

inline std::string operator+(const std::string& s, const AclTensorInfo& tensor) {
    return s + tensor.ToString();
}

inline std::string operator+(const AclTensorInfo& tensor, const std::string& s) {
    return tensor.ToString() + s;
}

namespace AclTensor {
size_t SizeOfTensor(const AclTensorInfo& tensor, bool host=true);
template <typename T>
AclTensorInfo ParseAttrsFromDumpData(const std::string &dumpPath, const uint8_t* data, const T& tensor,
                                     const std::string& io, uint32_t slot);
DebuggerErrno TransFormatD2H(AclTensorInfo& tensor);
DebuggerErrno TransDtype(AclTensorInfo& tensor, AclDtype to);

}
}
