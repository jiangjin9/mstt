#include <unordered_set>
#include <map>
#include <stdexcept>
#include <cstring>

#include "utils/DataTransform.hpp"
#include "utils/MathUtils.hpp"
#include "base/ErrorInfos.hpp"
#include "AclTensor.hpp"

namespace MindStudioDebugger {
namespace AclTensor {

using namespace MathUtils;

const static std::unordered_set<AclDtype> kSupportedDtypes = {
    AclDtype::DT_UNDEFINED,
    AclDtype::DT_FLOAT,
    AclDtype::DT_FLOAT16,
    AclDtype::DT_INT8,
    AclDtype::DT_UINT8,
    AclDtype::DT_INT16,
    AclDtype::DT_UINT16,
    AclDtype::DT_INT32,
    AclDtype::DT_INT64,
    AclDtype::DT_UINT32,
    AclDtype::DT_UINT64,
    AclDtype::DT_BOOL,
    AclDtype::DT_DOUBLE,
    AclDtype::DT_BF16,
    AclDtype::DT_COMPLEX64,
    AclDtype::DT_COMPLEX128,
};

const static std::unordered_set<AclFormat> kSupportedFormat = {
    AclFormat::FORMAT_NCHW,
    AclFormat::FORMAT_NHWC,
    AclFormat::FORMAT_ND,
    AclFormat::FORMAT_NC1HWC0,
    AclFormat::FORMAT_FRACTAL_Z,
    AclFormat::FORMAT_NC1HWC0_C04,
    AclFormat::FORMAT_FRACTAL_Z_C04,
    AclFormat::FORMAT_NC1KHKWHWC0,
    AclFormat::FORMAT_HWCN,
    AclFormat::FORMAT_NDHWC,
    AclFormat::FORMAT_NCDHW,
    AclFormat::FORMAT_DHWCN,
    AclFormat::FORMAT_DHWNC,
    AclFormat::FORMAT_NDC1HWC0,
    AclFormat::FORMAT_FRACTAL_Z_3D,
    AclFormat::FORMAT_C1HWNCoC0,
    AclFormat::FORMAT_FRACTAL_NZ,
    AclFormat::FORMAT_FRACTAL_ZN_LSTM,
    AclFormat::FORMAT_NCL,
};

const static std::map<AclDtype, size_t> typeSizeMap = {
    {AclDtype::DT_BOOL, 1},
    {AclDtype::DT_INT8, 1},
    {AclDtype::DT_UINT8, 1},
    {AclDtype::DT_INT16, 2},
    {AclDtype::DT_UINT16, 2},
    {AclDtype::DT_FLOAT16, 2},
    {AclDtype::DT_BF16, 2},
    {AclDtype::DT_INT32, 4},
    {AclDtype::DT_UINT32, 4},
    {AclDtype::DT_FLOAT, 4},
    {AclDtype::DT_INT64, 8},
    {AclDtype::DT_UINT64, 8}, 
    {AclDtype::DT_DOUBLE, 8},
    {AclDtype::DT_COMPLEX64, 8}, 
    {AclDtype::DT_COMPLEX128, 16}, 
};

const static std::map<std::pair<AclFormat, AclFormat>, TensorTransFunc> formatTransFuncMap = {
    /* {{from, to}, function} */
    {{AclFormat::FORMAT_HWCN, AclFormat::FORMAT_NCHW}, nullptr},
    {{AclFormat::FORMAT_NHWC, AclFormat::FORMAT_NCHW}, nullptr},
    {{AclFormat::FORMAT_FRACTAL_Z, AclFormat::FORMAT_NCHW}, FRAC_Z_TO_NCHW},
    {{AclFormat::FORMAT_FRACTAL_NZ, AclFormat::FORMAT_NCHW}, FRAC_NZ_TO_NCHW},
    {{AclFormat::FORMAT_NC1HWC0, AclFormat::FORMAT_NCHW}, NC1HWC0_TO_NCHW},
    {{AclFormat::FORMAT_NDC1HWC0, AclFormat::FORMAT_NCHW}, NDC1HWC0_TO_NCDHW},
    {{AclFormat::FORMAT_C1HWNCoC0, AclFormat::FORMAT_NCHW}, C1HWNCoC0_TO_NCHW},
    {{AclFormat::FORMAT_NC1HWC0_C04, AclFormat::FORMAT_NCHW}, NC1HWC0_C04_TO_NCHW},
    {{AclFormat::FORMAT_FRACTAL_Z_3D, AclFormat::FORMAT_NCHW}, FRAC_Z3D_TO_NCDHW},
};

enum kAxis4D : int { kN = 0, kC, kH, kW, kNchwDims };
enum Axis5D : int {
  N_ncdhw = 0,
  C_ncdhw,
  D_ncdhw,
  H_ncdhw,
  W_ncdhw,
  kNcdhw,
  N_ndc1hwc0 = 0,
  D_ndc1hwc0,
  C1_ndc1hwc0,
  H_ndc1hwc0,
  W_ndc1hwc0,
  C0_ndc1hwc0
};

constexpr int64_t kCubeSize = 16;
constexpr int64_t kCube16 = kCubeSize;
constexpr int64_t kCube32 = 32;
constexpr int64_t kCube64 = 64;
constexpr int64_t kCubeSize_C04 = 4;

constexpr size_t hwH = 1;
constexpr size_t hwW = 2;
constexpr size_t fnzW1 = 4;
constexpr size_t fnzH1 = 3;
constexpr size_t fnzH0 = 2;
constexpr size_t fnzW0 = 1;
constexpr size_t fzN0 = 1;
constexpr size_t fzNi = 2;
constexpr size_t fzC0 = 3;

static size_t EleNumOfTensor(const AclTensorInfo& tensor, bool host = true) {
    size_t num = 1;
    const ShapeVector& shape = host ? tensor.hostShape : tensor.deviceShape;
    for (auto dim : shape) {
        if (dim <= 0) {
            /* For dynamic shape which has negative dimensions, data size should be zero. */ 
            return 0;
        }

        if (SIZE_MAX / dim < num) {
            throw std::out_of_range(tensor.ToString() + ": Count of element over size_t.");
        }
        num *= static_cast<size_t>(dim);
    }
  return num;
}

static inline size_t SizeOfDtype(const AclTensorInfo& tensor) {
    auto it = typeSizeMap.find(tensor.dtype);
    if (it == typeSizeMap.end()) {
        return 0;
    }
    return it->second;
}

inline size_t SizeOfTensor(const AclTensorInfo& tensor, bool host = true) {
    size_t num = EleNumOfTensor(tensor, host);
    size_t eleSize = SizeOfDtype(tensor);
    if (SIZE_MAX / num < eleSize) {
        throw std::runtime_error(tensor.ToString() + ": Size over size_t.");
    }
    return num * eleSize;
}

static inline int64_t GetCubeSizeByType(const AclDtype& dtype) {
    if (dtype == AclDtype::DT_UINT8 || dtype == AclDtype::DT_INT8) {
        return kCube32;
    }

    if (dtype == AclDtype::DT_INT4) {
        return kCube64;
    }

    return kCube16;
}

static inline void AssertDim(const ShapeVector& shape, size_t dim)
{
    if (shape.size() != dim) {
        throw std::runtime_error("Dimension of tensor is expected to be " + std::to_string(dim)  + 
                                 ", but actually " + std::to_string(shape.size()) +".");
    }
}

static inline void AssertConsis(const AclTensorInfo& tensor)
{
    size_t ds = EleNumOfTensor(tensor, false);
    if (ds != EleNumOfTensor(tensor, true) || ds * SizeOfDtype(tensor) != tensor.dataSize) {
        throw std::runtime_error(tensor.ToString() + ": The internal data of Tensor is inconsistent.");
    }
}

template <typename T>
AclTensorInfo ParseAttrsFromDumpData(const std::string &dumpPath, uint8_t* data, const T& tensor,
                                     const std::string& io, uint32_t slot) {
    AclDtype dtype = tensor.data_type();
    if (kSupportedDtypes.find(dtype) == kSupportedDtypes.end()) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_UNKNOWN_FIELD,
                                        "Tensor(" +  dumpPath + "): Unknown dtype " +
                                        std::to_string(static_cast<int>(dtype)) + ".");
        return {};
    }

    AclFormat dFmt = tensor.format();
    if (kSupportedFormat.find(dFmt) == kSupportedFormat.end()) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_UNKNOWN_FIELD,
                                        "Tensor(" +  dumpPath + "): Unknown format " +
                                        std::to_string(static_cast<int>(dFmt)) + ".");
        return {};
    }

    ShapeVector dShape;
    std::transform(tensor.shape().dim().begin(), tensor.shape().dim().end(), std::back_inserter(dShape), SizeToS64);
    ShapeVector hShape;
    for (auto d : tensor.original_shape().dim()) {
        if (d > INT64_MAX) {
            ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_INFO, DebuggerErrno::ERROR_VALUE_OVERFLOW,
                                            "The value(" + std::to_string(d) + ") exceeds the max value of int64_t, " +
                                            "this maybe caused by the unfixed shape operaters.");
            hShape.clear();
            break;
        } 
        shape_to.push_back(SizeToS64(d));
    }

    // convert format to host format. It can be either NCHW or ND (non 4-dimemsions).
    AclFormat hFmt;
    if (hShape.size() == kDim4) {
        hFmt = AclFormat::FORMAT_NCHW;
    } else if (hShape.empty()) {
        hFmt = dFmt;
        hShape = dShape;
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_WARNING, DebuggerErrno::OK, tensor.ToString() +
                                        ": The host shape is empty, use device shape as host shape.");
    } else {
        hFmt = AclFormat::FORMAT_ND;
    }

    size_t dataSize = static_cast<size_t>(tensor.size());
    int32_t subFormat = tensor.sub_format();
    return AclTensorInfo{dumpPath, data, dtype, dFmt, hFmt, dShape, hShape, dataSize, subFormat, io, slot};
}

static inline void AllocTensorTransBuf(AclTensorInfo& tensor)
{
    tensor.transBuf.resize(SizeOfTensor(tensor));
}

static DebuggerErrno FRAC_Z_TO_NCHW_WITH_GROUPS(AclTensorInfo& tensor)
{
    AssertDim(tensor.hostShape, kDim4);
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    auto nDim = tensor.hostShape[kN];
    auto cDim = tensor.hostShape[kC];
    auto hDim = tensor.hostShape[kH];
    auto wDim = tensor.hostShape[kW];
    auto groups = tensor.subFormat;
    auto cinOri = cDim;
    auto coutOri = nDim / groups;

    if (cinOri == 0 || coutOri == 0) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_WARNING, DebuggerErrno::ERROR_INVALID_VALUE,
                                        tensor.ToString() + ": cin/cout ori must not equal to 0.");
        return DebuggerErrno::ERROR_INVALID_VALUE;
    }

    auto cubeK = GetCubeSizeByType(tensor.dtype);
    auto eMult = std::min(Lcm(Lcm(cinOri, cubeK) / cinOri, Lcm(coutOri, kCubeSize) / cinOri),
                          static_cast<int64_t>(groups));
    if (eMult == 0) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_WARNING, DebuggerErrno::ERROR_INVALID_VALUE,
                                        tensor.ToString() + ": The value of e_mult should be greater than 0.");
        return DebuggerErrno::ERROR_INVALID_VALUE;
    }

    auto cinOpt = AlignCeil(eMult * cinOri, cubeK);
    auto coutOpt = AlignCeil(eMult * coutOri, kCubeSize);
    auto c1Dim = cinOpt / cubeK;
    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);

    for (int64_t g = 0; g < groups; ++g) {
        for (int64_t c = 0; c < cDim; ++c) {
            for (int64_t h = 0; h < hDim; ++h) {
                for (int64_t w = 0; w < wDim; ++w) {
                    for (int64_t n = 0; n < coutOri; ++n) {
                        int64_t eVal = g % eMult;
                        int64_t dstCi = eVal * cinOri + c;
                        int64_t dstCo = eVal * coutOri + n;
                        int64_t srcCo = g * coutOri + n;
                        int64_t temporary = dstCi % cubeK;
                        int64_t devIdx = (g / eMult) * c1Dim * hDim * wDim * coutOpt * cubeK +
                                        (dstCi / cubeK) * hDim * wDim * coutOpt * cubeK + h * wDim * coutOpt * cubeK +
                                        w * coutOpt * cubeK + dstCo * cubeK + temporary;
                        int64_t hstIdx = srcCo * cDim * hDim * wDim + c * hDim * wDim + h * wDim + w;
                        /* 此处由偏移计算逻辑保障不会越界读写 */
                        std::memcpy(dst + hstIdx * dtypeSize, src + devIdx * dtypeSize, dtypeSize);
                    }
                }
            }
        }
    }
    return DebuggerErrno::OK;
}

static DebuggerErrno FRAC_Z_TO_NCHW(AclTensorInfo& tensor)
{
    if (tensor.subFormat > 1) {
        return FRAC_Z_TO_NCHW_WITH_GROUPS(tensor);
    }

    AssertDim(tensor.hostShape, kDim4);
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    auto n0 = tensor.deviceShape.at(fzN0);
    auto ni = tensor.deviceShape.at(fzNi);
    auto c0 = tensor.deviceShape.at(fzC0);
    auto n = tensor.hostShape[kN];
    auto c = tensor.hostShape[kC];
    auto h = tensor.hostShape[kH];
    auto w = tensor.hostShape[kW];
    auto nc = ni * n0;
    auto ncc0 = nc * c0;
    auto wncc0 = w * ncc0;
    auto hwncc0 = h * wncc0;
    auto hw = h * w;
    auto chw = c * hw;

    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);
    for (int64_t nIdx = 0; nIdx < n; nIdx++) {
        int64_t nHeadAddr = nIdx * chw;
        for (int64_t cIdx = 0; cIdx < c; cIdx++) {
            int64_t cHeadAddr = nHeadAddr + cIdx * hw;
            for (int64_t hIdx = 0; hIdx < h; hIdx++) {
                int64_t hHeadAddr = cHeadAddr + hIdx * w;
                for (int64_t wIdx = 0; wIdx < w; wIdx++) {
                    auto dstIdx = hHeadAddr + wIdx;
                    auto c1Idx = cIdx / c0;
                    auto c0Idx = cIdx % c0;
                    auto ncIdx = nIdx;
                    auto srcIdx = c1Idx * hwncc0 + hIdx * wncc0 + wIdx * ncc0 + ncIdx * c0 + c0Idx;
                    /* 此处由偏移计算逻辑保障不会越界读写 */
                    std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
                }
            }
        }
    }
    return DebuggerErrno::OK;
}

static void TransShapeToHwNz(const ShapeVector &hostShape, ShapeVector& hwShape)
{
    if (hostShape.size() == kDim1) {
        hwShape.push_back(1);
        hwShape.push_back(1);
        hwShape.push_back(hostShape[0]);
        return;
    }
    auto size = hostShape.size();
    int64_t times = 1;
    for (size_t i = 0; i != size - kDim2; i++) {
        times *= hostShape[i];
    }
    hwShape.push_back(times);
    hwShape.push_back(hostShape[size - kDim2]);
    hwShape.push_back(hostShape[size - kDim1]);
}

static DebuggerErrno FRAC_NZ_TO_NCHW(AclTensorInfo& tensor)
{
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    ShapeVector hwShape;
    TransShapeToHwNz(tensor.hostShape, hwShape);
    auto times = hwShape.at(0);
    auto h = hwShape.at(hwH);
    auto w = hwShape.at(hwW);
    auto hw = h * w;

    auto shapeSize = tensor.deviceShape.size();
    if (shapeSize < kDim4) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_WARNING, DebuggerErrno::ERROR_INVALID_VALUE,
                                        tensor.ToString() + ": Invalid shape size.");
        return DebuggerErrno::ERROR_INVALID_VALUE;
    }

    auto w1 = tensor.deviceShape[shapeSize - fnzW1];
    auto h1 = tensor.deviceShape[shapeSize - fnzH1];
    auto h0 = tensor.deviceShape[shapeSize - fnzH0];
    auto w0 = tensor.deviceShape[shapeSize - fnzW0];
    auto h1h0w0 = h1 * h0 * w0;
    auto w1h1h0w0 = w1 * h1h0w0;
    auto numW1 = w / w0;

    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);

    for (int64_t timesIdx = 0; timesIdx < times; timesIdx++) {
        auto timesHead = timesIdx * w1h1h0w0;
        auto srcTimesHead = timesIdx * hw;
        for (int64_t h1h0Idx = 0; h1h0Idx < h; h1h0Idx++) {
            auto h1h0Head = timesHead + h1h0Idx * w0;
            auto srcHHead = srcTimesHead + h1h0Idx * w;
            for (int64_t w1Idx = 0; w1Idx < numW1; w1Idx++) {
                for (int64_t i = 0; i < w0; ++i) {
                    int64_t srcIdx = h1h0Head + w1Idx * h1h0w0 + i;
                    int64_t dstIdx = srcHHead + w1Idx * w0 + i;
                    /* 此处由偏移计算逻辑保障不会越界读写 */
                    std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
                }
            }
            auto w1Head = numW1 * w0;
            for (int64_t w0Idx = 0; w1Head + w0Idx < w; w0Idx++) {
                auto srcWIdx = w1Head + w0Idx;
                int64_t srcIdx = h1h0Head + numW1 * h1h0w0 + w0Idx;
                int64_t dstIdx = srcHHead + srcWIdx;
                /* 此处由偏移计算逻辑保障不会越界读写 */
                std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
            }
        }
    }
    return DebuggerErrno::OK;
}

static DebuggerErrno NC1HWC0_TO_NCHW(AclTensorInfo& tensor)
{
    AssertDim(tensor.hostShape, kDim4);
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    auto n = tensor.hostShape[kN];
    auto c = tensor.hostShape[kC];
    auto h = tensor.hostShape[kH];
    auto w = tensor.hostShape[kW];
    auto c1 = tensor.deviceShape[kDim1];
    auto c0 = tensor.deviceShape[kDim4];

    auto hw = h * w;
    auto chw = c * hw;
    auto wc0 = w * c0;
    auto hwc0 = h * wc0;
    auto c1hwc0 = c1 * hwc0;

    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);
    for (int64_t nIndex = 0; nIndex < n; nIndex++) {
        int64_t nHeadAddr = nIndex * chw;
        for (int64_t cIndex = 0; cIndex < c; cIndex++) {
            int64_t cHeadAddr = nHeadAddr + cIndex * hw;
            for (int64_t hIndex = 0; hIndex < h; hIndex++) {
                int64_t hHeadAddr = cHeadAddr + hIndex * w;
                for (int64_t wIndex = 0; wIndex < w; wIndex++) {
                    int64_t dstIdx = hHeadAddr + wIndex;
                    int64_t c1Index = cIndex / c0;
                    int64_t c0Index = cIndex % c0;
                    int64_t srcIdx = nIndex * c1hwc0 + c1Index * hwc0 + hIndex * wc0 + wIndex * c0 + c0Index;
                    /* 此处由偏移计算逻辑保障不会越界读写 */
                    std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
                }
            }
        }
    }
    return DebuggerErrno::OK;
}

static DebuggerErrno NDC1HWC0_TO_NCDHW(AclTensorInfo& tensor)
{
    AssertDim(tensor.hostShape, kDim5);
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    auto n = tensor.hostShape[N_ncdhw];
    auto c = tensor.hostShape[C_ncdhw];
    auto d = tensor.hostShape[D_ncdhw];
    auto h = tensor.hostShape[H_ncdhw];
    auto w = tensor.hostShape[W_ncdhw];
    auto c1 = tensor.deviceShape[C1_ndc1hwc0];
    auto c0 = tensor.deviceShape[C0_ndc1hwc0];

    const int64_t cdhw = c * d * h * w;
    const int64_t dhw = d * h * w;
    const int64_t hw = h * w;
    const int64_t dc1hwc0 = d * c1 * h * w * c0;
    const int64_t c1hwc0 = c1 * h * w * c0;
    const int64_t hwc0 = h * w * c0;
    const int64_t wc0 = w * c0;

    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);
    for (int64_t nIndex = 0; nIndex < n; nIndex++) {
        int64_t nHead = nIndex * cdhw;
        for (int64_t cIndex = 0; cIndex < c; cIndex++) {
            int64_t cHead = nHead + cIndex * dhw;
            for (int64_t dIndex = 0; dIndex < d; dIndex++) {
                int64_t dHead = cHead + dIndex * hw;
                for (int64_t hIndex = 0; hIndex < h; hIndex++) {
                    int64_t hHead = dHead + hIndex * w;
                    for (int64_t wIndex = 0; wIndex < w; wIndex++) {
                        int64_t dstIdx = hHead + wIndex;
                        int64_t c1Index = cIndex / c0;
                        int64_t c0Index = cIndex % c0;
                        auto srcIdx = nIndex * dc1hwc0 + dIndex * c1hwc0 + c1Index * hwc0 + hIndex * wc0 +
                                      wIndex * c0 + c0Index;
                        /* 此处由偏移计算逻辑保障不会越界读写 */
                        std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
                    }
                }
            }
        }
    }
    return DebuggerErrno::OK;
}

static DebuggerErrno C1HWNCoC0_TO_NCHW(AclTensorInfo& tensor)
{
    AssertDim(tensor.hostShape, kDim4);
    AssertConsis(tensor);
    AllocTensorTransBuf(tensor);

    auto n = tensor.hostShape[kN];
    auto c = tensor.hostShape[kC];
    auto h = tensor.hostShape[kH];
    auto w = tensor.hostShape[kW];
    const int coIdx = 4;
    const int c0Idx = 5;
    auto co = tensor.deviceShape[coIdx];
    auto c0 = tensor.deviceShape[c0Idx];
    auto cubeK = GetCubeSizeByType(tensor.dtype);

    uint8_t* src = tensor.aclData;
    uint8_t* dst = tensor.transBuf.data();
    auto dtypeSize = SizeOfDtype(tensor);
    for (int64_t nIndex = 0; nIndex < n; nIndex++) {
        for (int64_t cIndex = 0; cIndex < c; cIndex++) {
            for (int64_t hIndex = 0; hIndex < h; hIndex++) {
                for (int64_t wIndex = 0; wIndex < w; wIndex++) {
                    int64_t dstIdx = nIndex * c * h * w + cIndex * h * w + hIndex * w + wIndex;
                    int64_t c1Index = cIndex / cubeK;
                    int64_t c0Index = cIndex % cubeK;
                    int64_t coIndex = c0Index;
                    int64_t srcIdx = c1Index * h * w * n * co * c0 + hIndex * w * n * co * c0 + wIndex * n * co * c0 +
                            nIndex * co * c0 + coIndex * c0 + c0Index;
                    /* 此处由偏移计算逻辑保障不会越界读写 */
                    std::memcpy(dst + dstIdx * dtypeSize, src + srcIdx * dtypeSize, dtypeSize);
                }
            }
        }
    }
    return DebuggerErrno::OK;
}

static DebuggerErrno NC1HWC0_C04_TO_NCHW(AclTensorInfo& tensor)
{

}

static DebuggerErrno FRAC_Z3D_TO_NCDHW(AclTensorInfo& tensor)
{

}

TensorTransFunc GetTensorTransFunc(AclFormat from, AclFormat to)
{
    auto it = formatTransFuncMap.find(std::make_pair(from, to));
    if (it == formatTransFuncMap.end()) {
        return nullptr;
    }

    return it->second;
}



}
}