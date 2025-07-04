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

#include "atb_probe/include/SaveExtra.h"

#include <string>
#include <unordered_map>
#include <vector>

#include "atb_probe/Override.h"
#include "atb_probe/include/Helper.h"
#include "common/Toolkit.h"
#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/Log.h"
#include "utils/Path.h"
#include "utils/Str.h"

namespace atb {
    namespace ExtraSpace {
        const std::vector<std::string> TENSOR_INFO_HEADER = {
            "CaseNum",      "CaseName",      "OpName",   "OpParam",   "InNum",     "InDType",     "InFormat",
            "InShape",      "OutNum",        "OutDType", "OutFormat", "OutShape",  "DataGenType", "DataGenRange",
            "InTensorFile", "OutTensorFile", "TestType", "TestLevel", "FromModel", "SocVersion",  "ExpectedError",
        };

        static void AddTensorAttributes(const std::vector<atb::Probe::Tensor> &tensors,
                                        Types::TensorInfo &info,
                                        std::string *dataGenTypes = nullptr) {
            bool first = true;
            for (const auto &tensor : tensors) {
                if (!first) {
                    info.dtype += ";";
                    info.format += ";";
                    info.dims += ";";
                    info.filePath += ";";
                    if (dataGenTypes) {
                        *dataGenTypes += ";";
                    }
                }
                info.dtype += tensor.dtype;
                info.format += tensor.format;
                info.dims += tensor.shape;
                info.filePath += Kit::GetNewPathForSave(tensor.filePath, Cst::SUBDIRNAME_DUMP_TENSOR).c_str();
                first = false;
                if (dataGenTypes) {
                    *dataGenTypes += "customize";
                }
            }
        }

        static std::vector<std::string> GetIOInfo(const uint16_t &caseNum, const atb::Probe::OpInfo &opInfo) {
            const std::string caseName = opInfo.opName + std::to_string(caseNum);
            Types::TensorInfo inInfo;
            std::string dataGenType;
            Types::TensorInfo outInfo;
            AddTensorAttributes(opInfo.inTensors, inInfo, &dataGenType);
            AddTensorAttributes(opInfo.outTensors, outInfo);

            const std::vector<std::string> inputStringParts = {
                caseName,
                opInfo.opName,
                opInfo.opParam,
                inInfo.dtype,
                inInfo.format,
                inInfo.dims,
                inInfo.filePath,
                outInfo.dtype,
                outInfo.format,
                outInfo.dims,
                outInfo.filePath,
                dataGenType,
            };
            for (const std::string &value : inputStringParts) {
                if (Kit::IsSpecialCharInjected(value)) {
                    return {};
                }
            }

            std::vector<std::string> fields = {
                std::to_string(caseNum),
                caseName,
                opInfo.opName,
                opInfo.opParam,
                std::to_string(opInfo.inTensors.size()),
                inInfo.dtype,
                inInfo.format,
                inInfo.dims,
                std::to_string(opInfo.outTensors.size()),
                outInfo.dtype,
                outInfo.format,
                outInfo.dims,
                dataGenType,
                "", // DataGenRange
                inInfo.filePath,
                outInfo.filePath,
                "", // TestType
                "", // TestLevel
                "", // FromModel
                "", // SocVersion
                "NO_ERROR",
            };
            return fields;
        }

        bool IsSaveTiling() {
            const std::string tilingFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_TILING);
            if (tilingFlag.empty()) {
                return false;
            }
            return StrSpace::Str2Int(tilingFlag.c_str(), 0, Cst::LINK_SAVE_TILING) != 0;
        }

        bool IsValidParam(const uint8_t *data, const uint64_t &dataSize, const std::string &filePath) {
            bool dataFlag = data != nullptr;
            bool dataSizeFlag = (dataSize <= Utility::SafePath::SIZE_10G) && (dataSize > 0);
            bool pathFlag = Kit::IsPathInGoal(filePath);
            return dataFlag && dataSizeFlag && pathFlag;
        }

        void SaveTiling(const uint8_t *data, const uint64_t &dataSize, const std::string &filePath) {
            Utility::fs::path tilingFilePath = Kit::GetNewPathForSave(filePath, Cst::SUBDIRNAME_TILING);
            Utility::SafePath::MakeParentDir(tilingFilePath);
            Utility::SaveBytes(data, tilingFilePath, dataSize, std::ios::out | std::ios::binary);
        }

        void SaveCpuProf(const uint64_t &executeCount, const std::string &opName, const std::string &st) {
            Utility::fs::path cpuFilePath = Utility::GetMsprobeDir() / ("step" + std::to_string(executeCount)) /
                                            ("rank" + Kit::PidTieRank::Get(getpid())) / "cpu_profiling_info.txt";
            Utility::SafePath::MakeParentDir(cpuFilePath);

            std::unordered_map<std::string, std::string> nameNumMap = StrSpace::Str2Map(st, ", ", ":");
            std::vector<std::string> header = Kit::GetColumns(nameNumMap);
            std::vector<std::string> content = Kit::GetElement(nameNumMap, header);
            header.insert(header.begin(), "opName");
            content.insert(content.begin(), opName);
            if (!Utility::fs::exists(cpuFilePath)) {
                const std::string newHeader = StrSpace::Join(header, "\t");
                Utility::SaveTxt(newHeader, cpuFilePath, std::ios_base::app);
            }
            const std::string newContent = StrSpace::Join(content, "\t");
            Utility::SaveTxt(newContent, cpuFilePath, std::ios_base::app);
        }

        void SaveInfo(const uint64_t &executeCount, const atb::Probe::OpInfo &opInfo, const std::string &fileName) {
            Utility::fs::path opPath = Utility::GetMsprobeDir() / ("step" + std::to_string(executeCount)) /
                                       ("rank" + Kit::PidTieRank::Get(getpid())) / fileName;
            Utility::SafePath::MakeParentDir(opPath);
            uint16_t caseNum = Utility::fs::exists(opPath) ? Kit::GetLineNum(opPath.c_str()) : 1;
            if (!Utility::fs::exists(opPath)) {
                const std::string newHeader = StrSpace::Join(TENSOR_INFO_HEADER, "\t");
                Utility::SaveTxt(newHeader, opPath, std::ios_base::app);
            }
            std::vector<std::string> content = GetIOInfo(caseNum, opInfo);
            std::string newContent = StrSpace::Join(content, "\t");
            Utility::SaveTxt(newContent, opPath, std::ios_base::app);
        }

        bool IsSaveParam() {
            const std::string paramFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_PARAM);
            if (paramFlag.empty()) {
                return false;
            }
            return StrSpace::Str2Int(paramFlag.c_str(), 0, Cst::LINK_SAVE_PARAM) != 0;
        }

    } // namespace ExtraSpace
} // namespace atb
