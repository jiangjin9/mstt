#pragma once

#include <string>
#include <vector>

#include "include/ErrorCode.hpp"
#include "ThirdParty/ACL/AclDumpData.pb.h"

namespace MindStudioDebugger {

using ShapeValueDType = int64_t;
using ShapeVector = std::vector<ShapeValueDType>;
using ShapeArray = std::vector<ShapeVector>;
using AclDtype = AclDumpData::OutputDataType;
using AclFormat = AclDumpData::OutputFormat;

constexpr uint8_t kDim1 = 1;
constexpr uint8_t kDim2 = 2;
constexpr uint8_t kDim3 = 3;
constexpr uint8_t kDim4 = 4;
constexpr uint8_t kDim5 = 5;
constexpr uint8_t kDim6 = 6;

struct AclTensorInfo {
    std::string dumpPath;
    uint8_t* aclData;
    AclDtype dtype;
    AclFormat deviceFmt;
    AclFormat hostFmt;
    ShapeVector deviceShape;
    ShapeVector hostShape;
    size_t dataSize;
    int32_t subFormat;
    std::string inout;
    uint32_t slot;
    std::vector<uint8_t> transBuf;

    std::string ToString() const {
        return "AclTensor(path=" + dumpPath + ",dtype=" + std::to_string(dtype) + ",inout=" + inout + ")";
    }
};

using TensorTransFunc = DebuggerErrno (*)(AclTensorInfo &);

namespace AclTensor {

inline size_t SizeOfTensor(const AclTensorInfo& tensor, bool host = true);
template <typename T>
AclTensorInfo ParseAttrsFromDumpData(const std::string &dumpPath, uint8_t* data, const T& tensor, const std::string& io,
                                     uint32_t slot);
TensorTransFunc GetTensorTransFunc(AclFormat from, AclFormat to);


}
}
