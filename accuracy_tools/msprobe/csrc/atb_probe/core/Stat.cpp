/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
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

#include "atb_probe/include/Stat.h"

#include <sstream>
#include <string>

#include <zlib.h>

#include "atb_probe/include/Helper.h"
#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/Exception.h"
#include "utils/IO.h"
#include "utils/Log.h"
#include "utils/Str.h"

namespace Stat {
    inline constexpr int K_CRC_HEX_WIDTH = 8;
    inline constexpr int K_FLOAT16_EXP_BITS = 5;
    inline constexpr int K_FLOAT16_MANT_BITS = 10;
    inline constexpr int K_BFLOAT16_EXP_BITS = 8;
    inline constexpr int K_BFLOAT16_MANT_BITS = 7;

    template <typename T> std::string ComputeCRC32(const T *data, size_t count) {
        const unsigned char *bytePtr = static_cast<const unsigned char *>(static_cast<const void *>(data));
        size_t byteSize = count * sizeof(T);

        uLong crc = crc32(0L, Z_NULL, 0);
        crc = crc32(crc, bytePtr, byteSize);

        std::stringstream ss;
        ss << std::hex << std::setw(K_CRC_HEX_WIDTH) << std::setfill('0') << crc;
        return ss.str();
    }

    static uint64_t GetCountFromDType(const std::string &dtypeKey, const uint64_t &dataSize) {
        auto it = Utility::dtypeMap.find(dtypeKey);
        if (it != Utility::dtypeMap.end()) {
            uint64_t elemSize = it->second.elemSize;
            uint64_t count = dataSize / elemSize;
            return count;
        } else {
            throw Utility::MsprobeException("Invalid dtype: " + dtypeKey);
        }
    }

    static std::string GetDtype(const std::string &dtypeKey) {
        auto it = Utility::dtypeMap.find(dtypeKey);
        if (it != Utility::dtypeMap.end()) {
            return it->second.dtypeName;
        } else {
            LOG_WARNING << "Unsupported dtype: " << dtypeKey;
            return "Unknown";
        }
    }

    static float ConvertToFloat32(const uint16_t value, const size_t exponentBits, const size_t mantissaBits) {
        // Determine the bias of the semi-precision type
        int32_t exponentBias = (1 << (exponentBits - 1)) - 1;
        // Obtain the mask
        uint16_t exponentMask = ((1 << exponentBits) - 1) << mantissaBits;
        uint16_t mantissaMask = (1 << mantissaBits) - 1;
        uint16_t signMask = 1 << (exponentBits + mantissaBits);
        // Extract symbol bits
        int sign = (value & signMask) ? -1 : 1;
        // Extract index and mantissa
        int32_t rawExponent = (value & exponentMask) >> mantissaBits;
        uint32_t mantissa = value & mantissaMask;
        // Handle special values
        if (rawExponent == (1 << exponentBits) - 1) { // All 1s represent NaN or infinity
            if (mantissa != 0) {
                return std::numeric_limits<float>::quiet_NaN(); // NaN
            } else {
                return sign * std::numeric_limits<float>::infinity(); // Infinity
            }
        } else if (rawExponent == 0) { // Exponents with all zeros indicate non-normalized numbers or zeros
            if (mantissa == 0) {
                return sign * 0.0f; // Zero
            } else {
                // Unnormalized number
                float result = sign * std::ldexp(static_cast<float>(mantissa),
                                                 1 - static_cast<int>(exponentBias) - static_cast<int>(mantissaBits));
                return result;
            }
        }
        // Normalized number
        float normalizedMantissa = 1.0f + static_cast<float>(mantissa) / (1 << mantissaBits);
        float result = sign * std::ldexp(normalizedMantissa, rawExponent - exponentBias);
        return result;
    }

    template <typename T> Types::TensorStats ComputeStats(Types::TensorInfo info) {
        const T *ptr = static_cast<const T *>(info.hostData);
        uint64_t count = GetCountFromDType(info.dtype, info.dataSize);

        double mean = 0.0;
        double m2 = 0.0; // sum of squares of differences from the current mean
        double minVal = static_cast<double>(ptr[0]);
        double maxVal = static_cast<double>(ptr[0]);

        for (uint64_t i = 0; i < count; ++i) {
            double val = static_cast<double>(ptr[i]);
            // Update min/max
            if (val > maxVal) {
                maxVal = val;
            }
            if (val < minVal) {
                minVal = val;
            }
            // Welford's online update
            double delta = val - mean;
            mean += delta / (i + 1);
            m2 += delta * (val - mean); // (val - new_mean)
        }

        Types::TensorStats stats;
        stats.type = "Tensor";
        stats.dtype = GetDtype(info.dtype);
        stats.shape = StrSpace::SplitToInt(info.dims, ",");
        stats.mean = mean;
        stats.min = minVal;
        stats.max = maxVal;
        stats.norm = std::sqrt(m2 + count * mean * mean); // Equivalent to sqrt(sum(x^2))
        std::string summary_mode = StrSpace::GetEnvVar(Cst::LINK_SUMMARY_MODE);
        stats.crc32 = (summary_mode == "md5") ? ComputeCRC32(ptr, count * sizeof(T)) : "";
        return stats;
    }

    Types::TensorStats ComputeStatsFloat16(const Types::TensorInfo &info) {
        const uint16_t *ptr = static_cast<const uint16_t *>(info.hostData);
        uint64_t count = GetCountFromDType(info.dtype, info.dataSize);

        size_t exponentBits, mantissaBits;
        if (info.dtype == "1") { // float16
            exponentBits = K_FLOAT16_EXP_BITS;
            mantissaBits = K_FLOAT16_MANT_BITS;
        } else if (info.dtype == "27") { // bfloat16
            exponentBits = K_BFLOAT16_EXP_BITS;
            mantissaBits = K_BFLOAT16_MANT_BITS;
        } else {
            throw Utility::MsprobeException("Unsupported dtype in float16-compatible handler.");
        }

        // Initialize Welford variables
        double mean = 0.0;
        double m2 = 0.0;
        float firstVal = ConvertToFloat32(ptr[0], exponentBits, mantissaBits);
        double minVal = firstVal;
        double maxVal = firstVal;

        for (uint64_t i = 0; i < count; ++i) {
            float val = ConvertToFloat32(ptr[i], exponentBits, mantissaBits);

            if (val > maxVal) {
                maxVal = val;
            }
            if (val < minVal) {
                minVal = val;
            }
            // Welford update
            double delta = val - mean;
            mean += delta / (i + 1);
            m2 += delta * (val - mean);
        }

        Types::TensorStats stats;
        stats.type = "Tensor";
        stats.dtype = GetDtype(info.dtype);
        stats.shape = StrSpace::SplitToInt(info.dims, ",");
        stats.mean = mean;
        stats.min = minVal;
        stats.max = maxVal;
        stats.norm = std::sqrt(m2 + count * mean * mean); // Equivalent to sqrt(sum(val^2))

        std::string summary_mode = StrSpace::GetEnvVar(Cst::LINK_SUMMARY_MODE);
        stats.crc32 = (summary_mode == "md5") ? ComputeCRC32(ptr, count * sizeof(uint16_t)) : "";

        return stats;
    }

    Types::TensorStats Compute(const Types::TensorInfo &info) {
        const std::string &dtype = info.dtype;
        if (dtype == "1" || dtype == "27") {
            // float16 or bfloat16
            return ComputeStatsFloat16(info);
        }
        if (dtype == "0") {
            return ComputeStats<float>(info);
        } else if (dtype == "2") {
            return ComputeStats<int8_t>(info);
        } else if (dtype == "3") {
            return ComputeStats<int32_t>(info);
        } else if (dtype == "4") {
            return ComputeStats<uint8_t>(info);
        } else if (dtype == "6") {
            return ComputeStats<int16_t>(info);
        } else if (dtype == "7") {
            return ComputeStats<uint16_t>(info);
        } else if (dtype == "8") {
            return ComputeStats<uint32_t>(info);
        } else if (dtype == "9") {
            return ComputeStats<int64_t>(info);
        } else if (dtype == "10") {
            return ComputeStats<uint64_t>(info);
        } else if (dtype == "11") {
            return ComputeStats<double>(info);
        } else if (dtype == "12") {
            return ComputeStats<bool>(info);
        } else {
            throw Utility::MsprobeException("Unsupported dtype in ComputeByDType: " + dtype);
        }
    }

} // namespace Stat
