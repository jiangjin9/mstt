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

#ifndef ATB_PROBE_OVERRIDE_H
#define ATB_PROBE_OVERRIDE_H

#include <string>
#include <vector>

#define EXPORT_LLM __attribute__((visibility("default")))

namespace atb {
    class Probe {
    public:
        struct Tensor {
            std::string dtype;
            std::string format;
            std::string shape;
            std::string filePath;
        };

        struct OpInfo {
            const std::string &opName;
            const std::string &opParam;
            const std::vector<atb::Probe::Tensor> &inTensors;
            const std::vector<atb::Probe::Tensor> &outTensors;
        };

    public:
        EXPORT_LLM static bool IsOverflowCheck();
        EXPORT_LLM static bool ReportOperationGraphEnable();
        EXPORT_LLM static void ReportOperationGraph(const std::string &opName, const std::string &graph);
        EXPORT_LLM static bool IsTensorNeedSave(const std::vector<int64_t> &ids, const std::string &optype);
        EXPORT_LLM static bool IsSaveTensorDesc();
        EXPORT_LLM static bool IsExecuteCountInRange(const uint64_t executeCount);
        EXPORT_LLM static bool IsSaveTiling();
        EXPORT_LLM static void SaveTiling(const uint8_t *data, uint64_t dataSize, const std::string &filePath);
        EXPORT_LLM static bool ReportOperationStatisticEnable();
        EXPORT_LLM static void
        ReportOperationSetupStatistic(const uint64_t executeCount, const std::string &opname, const std::string &st);
        EXPORT_LLM static bool IsSaveTensorBefore();
        EXPORT_LLM static bool IsSaveTensorData();
        EXPORT_LLM static void SaveTensor(const std::string &format,
                                          const std::string &dtype,
                                          const std::string &dims,
                                          const void *hostData,
                                          uint64_t dataSize,
                                          const std::string &filePath);
        EXPORT_LLM static bool IsSaveTensorAfter();
        EXPORT_LLM static bool ReportOperationIOTensorEnable();
        EXPORT_LLM static void ReportOperationIOTensor(const size_t executeCount,
                                                       const std::string &opName,
                                                       const std::string &opParam,
                                                       const std::vector<atb::Probe::Tensor> &inTensors,
                                                       const std::vector<atb::Probe::Tensor> &outTensors);
        EXPORT_LLM static bool ReportKernelIOTensorEnable();
        EXPORT_LLM static void ReportKernelIOTensor(const size_t executeCount,
                                                    const std::string &opName,
                                                    const std::string &opParam,
                                                    const std::vector<atb::Probe::Tensor> &inTensors,
                                                    const std::vector<atb::Probe::Tensor> &outTensors);

        EXPORT_LLM static bool IsSaveParam();
        EXPORT_LLM static void SaveParam(const std::string &param, const std::string &filePath);

        EXPORT_LLM static bool IsOverflowStop();
        EXPORT_LLM static void ReportOverflowKernel(const std::string &kernelPath);
    };
} // namespace atb

#endif
