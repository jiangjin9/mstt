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

#include "atb_probe/Override.h"

#include <string>
#include <vector>

#include "atb_probe/include/Helper.h"
#include "atb_probe/include/SaveExtra.h"
#include "atb_probe/include/SaveGraph.h"
#include "atb_probe/include/SaveTensor.h"
#include "atb_probe/include/Stat.h"
#include "common/Toolkit.h"
#include "utils/Constant.h"
#include "utils/DataType.h"
#include "utils/IO.h"
#include "utils/Log.h"
#include "utils/Path.h"
#include "utils/Str.h"

namespace atb {
    // overflow
    bool atb::Probe::IsOverflowCheck() {
        // ⬇ Priority handling logic.
        Kit::SetLogLevel();
        // ⬆ The first function to be called, sets the global log level.
        const std::string taskEnvVar = StrSpace::GetEnvVar(Cst::LINK_DUMP_TASK);
        return taskEnvVar == Cst::TASK_OVERFLOW;
    }

    bool atb::Probe::ReportOperationGraphEnable() {
        return true;
    }

    void atb::Probe::ReportOperationGraph(const std::string &opName, const std::string &graph) {
        Utility::ordered_json graphJson = StrSpace::Str2Json(graph);
        GraphSpace::CheckInputValid(opName, graphJson);
        GraphSpace::RegisterLayer(opName, graph);
        Utility::ordered_json constructedGraph = GraphSpace::Build(graphJson);
        Utility::fs::path graphPath = Utility::GetMsprobeDir() / "model" / (opName + ".json");
        Utility::SafePath::MakeParentDir(graphPath);
        Utility::SaveJson(constructedGraph, graphPath.string(), std::ios::out);
        LOG_INFO << "Graph structure of " << opName << " is already built. Path: " << graphPath.c_str();
    }

    bool atb::Probe::IsTensorNeedSave(const std::vector<int64_t> &ids, const std::string &optype) {
        const std::string opidEnvVar = StrSpace::GetEnvVar(Cst::LINK_SAVE_TENSOR_IDS);      // 2_1_3,1,5_2
        const std::string opNameEnvVar = StrSpace::GetEnvVar(Cst::LINK_SAVE_TENSOR_RUNNER); // Lin,SelfAttention
        if (opidEnvVar.empty() && opNameEnvVar.empty()) {
            return true;
        }
        if (!opidEnvVar.empty() && TensorSpace::IsOpidMatch(ids, opidEnvVar)) {
            return true;
        }
        if (!opNameEnvVar.empty() && TensorSpace::IsOpNameMatch(optype, opNameEnvVar)) {
            return true;
        }
        return false;
    }

    bool atb::Probe::IsSaveTensorDesc() {
        return true;
    }

    bool atb::Probe::IsExecuteCountInRange(const uint64_t executeCount) {
        return StrSpace::IsValueInGoal(Cst::LINK_STEP, executeCount);
    }

    bool atb::Probe::ReportOperationStatisticEnable() {
        const std::string cpuProfFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_CPU_PROFILING);
        if (cpuProfFlag.empty()) {
            return false;
        }
        return StrSpace::Str2Int(cpuProfFlag.c_str(), 0, Cst::LINK_SAVE_CPU_PROFILING) != 0;
    }

    void atb::Probe::ReportOperationSetupStatistic(const uint64_t executeCount,
                                                   const std::string &opname,
                                                   const std::string &st) {
        const uint64_t realStep = executeCount - 1;
        bool flag = atb::Probe::IsExecuteCountInRange(realStep);
        if (!flag) {
            return;
        }
        ExtraSpace::SaveCpuProf(realStep, opname, st);
    }

    bool atb::Probe::ReportKernelIOTensorEnable() {
        const std::string kernelFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_KERNEL_INFO);
        if (kernelFlag.empty()) {
            return false;
        }
        return StrSpace::Str2Int(kernelFlag.c_str(), 0, Cst::LINK_SAVE_KERNEL_INFO) != 0;
    }

    void atb::Probe::ReportKernelIOTensor(const size_t executeCount,
                                          const std::string &opName,
                                          const std::string &opParam,
                                          const std::vector<atb::Probe::Tensor> &inTensors,
                                          const std::vector<atb::Probe::Tensor> &outTensors) {
        bool flag = atb::Probe::IsExecuteCountInRange(executeCount);
        if (!flag) {
            return;
        }
        atb::Probe::OpInfo opInfo{opName, opParam, inTensors, outTensors};
        ExtraSpace::SaveInfo(executeCount, opInfo, "kernel_io_info.txt");
    }

    bool atb::Probe::ReportOperationIOTensorEnable() {
        const std::string opFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_OP_INFO);
        if (opFlag.empty()) {
            return false;
        }
        return StrSpace::Str2Int(opFlag.c_str(), 0, Cst::LINK_SAVE_OP_INFO) != 0;
    }

    void atb::Probe::ReportOperationIOTensor(const size_t executeCount,
                                             const std::string &opName,
                                             const std::string &opParam,
                                             const std::vector<atb::Probe::Tensor> &inTensors,
                                             const std::vector<atb::Probe::Tensor> &outTensors) {
        bool flag = atb::Probe::IsExecuteCountInRange(executeCount);
        if (!flag) {
            return;
        }
        atb::Probe::OpInfo opInfo{opName, opParam, inTensors, outTensors};
        ExtraSpace::SaveInfo(executeCount, opInfo, "operation_io_info.txt");
    }

    bool atb::Probe::IsSaveTiling() {
        return true;
    }

    void atb::Probe::SaveTiling(const uint8_t *data, uint64_t dataSize, const std::string &filePath) {
        // ⬇ Mandatory steps for providing dump information: 1. PID and rank 2. PID and dump.json.
        Kit::PidTieRank::Add(filePath);
        bool hasDumpJson = Kit::DumpJsonManager::Instance().IsHas(filePath);
        if (!hasDumpJson) {
            Types::ArgsDumpJsonInit args;
            std::string bufferSize = StrSpace::GetEnvVar(Cst::LINK_BUFFER_SIZE);
            args.bufferSize = StrSpace::Str2Int(bufferSize.c_str(), Cst::BUFFER_SIZE, Cst::LINK_BUFFER_SIZE);
            args.task = StrSpace::GetEnvVar(Cst::LINK_DUMP_TASK);
            args.level = StrSpace::GetEnvVar(Cst::LINK_DUMP_LEVEL);
            args.framework = Cst::FRAMEWORK_MINDIELLM;
            args.outputDir = Kit::GetRankDir(filePath);
            Kit::DumpJsonManager::Instance().Create(filePath, args);
        }
        // ⬆ The above parts are unrelated to SaveTiling.
        bool saveFlag = ExtraSpace::IsSaveTiling();
        if (!saveFlag) {
            return;
        }
        bool validFlag = ExtraSpace::IsValidParam(data, dataSize, filePath);
        if (!validFlag) {
            return;
        }
        ExtraSpace::SaveTiling(data, dataSize, filePath);
    }

    bool atb::Probe::IsSaveTensorBefore() {
        return true;
    }

    bool atb::Probe::IsSaveTensorData() {
        return true;
    }

    void atb::Probe::SaveTensor(const std::string &format,
                                const std::string &dtype,
                                const std::string &dims,
                                const void *hostData,
                                uint64_t dataSize,
                                const std::string &filePath) {
        Types::TensorInfo inputFile{format, dtype, dims, hostData, dataSize, filePath};
        if (!TensorSpace::IsExpectedTensor(inputFile)) {
            return;
        }
        const std::string taskFlag = StrSpace::GetEnvVar(Cst::LINK_DUMP_TASK);
        if (taskFlag.empty()) {
            return;
        }
        Types::TensorStats stat = Stat::Compute(inputFile);
        Types::PathInfo pInfo = Kit::GetPathInfo(filePath);
        Kit::DumpJson *dumpJson = Kit::DumpJsonManager::Instance().Get(filePath);
        if (dumpJson != nullptr) {
            dumpJson->UpdateStat(pInfo.nodeName, pInfo.inOut, pInfo.argsName, stat);
        } else {
            LOG_ERROR << "DumpJson is nullptr, can not update stat.";
        }
        if (taskFlag == Cst::TASK_TENSOR) {
            dumpJson->AddTensorDir(inputFile.filePath);
            TensorSpace::Save(inputFile);
        }
    }

    bool atb::Probe::IsSaveTensorAfter() {
        return true;
    }   

    bool atb::Probe::IsSaveParam() {
        const std::string paramFlag = StrSpace::GetEnvVar(Cst::LINK_SAVE_PARAM);
        if (paramFlag.empty()) {
            return false;
        }
        return StrSpace::Str2Int(paramFlag.c_str(), 0, Cst::LINK_SAVE_PARAM) != 0;
    }

    void atb::Probe::SaveParam(const std::string &param, const std::string &filePath) {
        // ⬇ Temporary solution: Wait until everything finishes running before checking the cache.
        Kit::DumpJson *dumpJson = Kit::DumpJsonManager::Instance().Get(filePath);
        if (dumpJson != nullptr) {
            dumpJson->Flush();
        } else {
            LOG_ERROR << "DumpJson is nullptr, can not flush cache.";
        }
        // ⬆
        bool flag = ExtraSpace::IsSaveParam() && Kit::IsPathInGoal(filePath);
        if (!flag) {
            return;
        }
        std::string newFilePath = Kit::GetNewPathForSave(filePath, Cst::SUBDIRNAME_DUMP_TENSOR);
        Utility::SafePath::MakeParentDir(newFilePath);
        Utility::SaveJson(StrSpace::Str2Json(param), newFilePath, std::ios::out);
    }

    bool atb::Probe::IsOverflowStop() {
        const std::string isExit = StrSpace::GetEnvVar(Cst::LINK_STOP);
        if (isExit.empty()) {
            return false;
        }
        return StrSpace::Str2Int(isExit.c_str(), 0, Cst::LINK_STOP) != 0;
    }

    void atb::Probe::ReportOverflowKernel(const std::string &kernelPath) {
        return;
    }

} // namespace atb
