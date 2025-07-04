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

#include "utils/IO.h"

#include <fstream>
#include <string>
#include <vector>

#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/Exception.h"
#include "utils/Log.h"
#include "utils/Path.h"
#include "utils/Str.h"

namespace Utility {
    static void PrintSaveFailMsg(const std::exception &e, const std::string &filePath, const uint64_t dataSize) {
        LOG_ERROR << "Exception during write: " << e.what();
        bool tagSpaceFree = SafePath::IsDiskSpaceValid(filePath, dataSize);
        LOG_ERROR << "  Possible check 1: Disk space - 1 (sufficient), 0 (insufficient), current: " << tagSpaceFree;
    }

    template <typename T>
    void SaveRawNpy(const std::vector<T> &data,
                    const std::string &filePath,
                    const std::vector<size_t> &shape,
                    const std::string &descrDtype) {
        static_assert(std::is_trivially_copyable<T>::value, "T must be trivially copyable");

        std::ofstream out(filePath, std::ios::binary);
        if (!out) {
            throw MsprobeException("Cannot open file: " + filePath);
        }

        std::string magic = "\x93NUMPY";
        uint8_t major = 1;
        uint8_t minor = 0;

        std::ostringstream headerStream;
        headerStream << "{'descr': '" << descrDtype << "', 'fortran_order': False, 'shape': (";
        for (size_t i = 0; i < shape.size(); ++i) {
            headerStream << shape[i];
            if (i != shape.size() - 1)
                headerStream << ", ";
        }
        if (shape.size() == 1)
            headerStream << ",";
        headerStream << "), }";

        std::string header = headerStream.str();
        size_t padding = 16 - ((magic.size() + 2 + 2 + header.size()) % 16);
        header.append(padding, ' ');
        header += '\n';

        out.write(magic.c_str(), magic.size());
        out.put(static_cast<char>(major));
        out.put(static_cast<char>(minor));

        uint16_t hlen = static_cast<uint16_t>(header.size());
        char buf[sizeof(hlen)];
        std::memcpy(buf, &hlen, sizeof(hlen));
        out.write(buf, sizeof(hlen));

        out.write(header.c_str(), header.size());

        try {
            std::vector<char> rawBytes(data.size() * sizeof(T));
            std::memcpy(rawBytes.data(), data.data(), rawBytes.size());
            out.write(rawBytes.data(), rawBytes.size());
        } catch (const std::exception &e) {
            PrintSaveFailMsg(e, filePath, data.size() * sizeof(T));
        }
    }

    static void SaveStringNpy(const std::vector<std::string> &strings,
                              const std::string &filePath,
                              const std::vector<size_t> &shape) {
        if (strings.empty()) {
            throw MsprobeException("Invalid or empty string array.");
        }
        size_t maxStrLen = 0;
        for (const auto &s : strings) {
            maxStrLen = std::max(maxStrLen, s.size());
        }
        std::vector<char> flatData(strings.size() * maxStrLen, '\0');
        for (size_t i = 0; i < strings.size(); ++i) {
            std::memcpy(&flatData[i * maxStrLen], strings[i].c_str(), std::min(strings[i].size(), maxStrLen));
        }
        std::string descrDtype = "|S" + std::to_string(maxStrLen);
        SaveRawNpy(flatData, filePath, shape, descrDtype);
    }

    void SaveJson(const ordered_json &data, const std::string &path, const std::ios_base::openmode &mode) {
        SafePath checker(path, SafePath::PathType::FILE, SafePath::Mode::WRITE, 0, ".json");
        std::string validatedPath = checker.Check(false);
        std::ofstream outfile(validatedPath, mode);
        if (outfile.is_open()) {
            outfile << data.dump(Cst::INDENT_WIDTH) << std::endl;
            outfile.close();
            SafePath::ChangePermission(validatedPath, SafePath::PERM_640);
        } else {
            LOG_ERROR << "Unable to open file! File path: " << validatedPath;
        }
    }

    void SaveBytes(const uint8_t *data,
                   const fs::path &path,
                   const uint64_t &dataSize,
                   const std::ios_base::openmode &mode) {
        SafePath checker(path, SafePath::PathType::FILE, SafePath::Mode::WRITE, 0, ".bin");
        std::string validatedPath = checker.Check(false);
        std::ofstream outfile(validatedPath, mode);
        if (outfile.is_open()) {
            try {
                outfile.write(static_cast<const char *>(static_cast<const void *>(data)), dataSize);
                outfile.close();
                SafePath::ChangePermission(validatedPath, SafePath::PERM_640);
            } catch (const std::exception &e) {
                PrintSaveFailMsg(e, validatedPath, dataSize);
            }
        } else {
            LOG_ERROR << "Unable to open file. File path: " << validatedPath;
        }
    }

    const std::unordered_map<std::string, Types::DTypeInfo> dtypeMap = {
        {"0", {sizeof(float), "<f4", "float32"}},
        {"1", {2, "<f2", "float16"}},
        {"2", {sizeof(int8_t), "<i1", "int8"}},
        {"3", {sizeof(int32_t), "<i4", "int32"}},
        {"4", {sizeof(uint8_t), "<u1", "uint8"}},
        {"6", {sizeof(int16_t), "<i2", "int16"}},
        {"7", {sizeof(uint16_t), "<u2", "uint16"}},
        {"8", {sizeof(uint32_t), "<u4", "uint32"}},
        {"9", {sizeof(int64_t), "<i8", "int64"}},
        {"10", {sizeof(uint64_t), "<u8", "uint64"}},
        {"11", {sizeof(double), "<f8", "float64"}},
        {"12", {sizeof(bool), "|b1", "bool"}},
        // "13" string
        {"16", {sizeof(double), "<c8", "complex64"}},       // complex64: float32 x2
        {"17", {2 * sizeof(double), "<c16", "complex128"}}, // complex128: float64 x2
        {"27", {2, "<u2", "bfloat16"}},
    };

    void SaveNpy(const std::string &dtypeKey,
                 const std::vector<size_t> &shape,
                 const void *data,
                 const uint64_t &dataSize,
                 const std::string &path) {
        SafePath checker(path, SafePath::PathType::FILE, SafePath::Mode::WRITE, 0, ".npy");
        std::string validatedPath = checker.Check(false);

        if (dtypeKey != "13") {
            auto it = dtypeMap.find(dtypeKey);
            if (it != dtypeMap.end()) {
                const Types::DTypeInfo &info = it->second;
                const auto *bytePtr = static_cast<const uint8_t *>(data);
                std::vector<uint8_t> byteVec(bytePtr, bytePtr + dataSize);
                SaveRawNpy(byteVec, validatedPath, shape, info.descrDtype);
            } else {
                LOG_ERROR << "Unsupported dtype: " << dtypeKey;
            }
        } else {
            auto stringVecPtr = static_cast<const std::vector<std::string> *>(data);
            SaveStringNpy(*stringVecPtr, validatedPath, shape);
        }
    }

    void SaveTxt(const std::string &data, const std::string &path, const std::ios_base::openmode &mode) {
        SafePath checker(path, SafePath::PathType::FILE, SafePath::Mode::WRITE, 0, ".txt");
        std::string validatedPath = checker.Check(false);
        std::ofstream outfile(validatedPath, mode);
        if (outfile.is_open()) {
            outfile << data << std::endl;
            outfile.close();
            SafePath::ChangePermission(validatedPath, SafePath::PERM_640);
        } else {
            LOG_ERROR << "Unable to open file. File path: " << validatedPath;
        }
    }
} // namespace Utility
