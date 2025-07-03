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

#include "atb_probe/include/SaveGraph.h"

#include <string>

#include "common/Toolkit.h"
#include "utils/DataType.h"
#include "utils/Exception.h"
#include "utils/IO.h"
#include "utils/Log.h"

namespace GraphSpace {
    uint32_t g_maxDeep = 1000;
    static Types::LayerGraphMap g_layerGraphMap;
    static Types::ModelGraphMap g_modelGraphMap;

    static void AddTensors(Utility::ordered_json &newJson,
                           std::vector<std::string> &rootNames,
                           const std::string &opName,
                           const std::string &tensorType,
                           const std::string &jsonKey,
                           size_t count) {
        for (size_t i = 0; i < count; ++i) {
            std::string tensorName = opName + "_" + tensorType + "_" + std::to_string(i);
            newJson[jsonKey].emplace_back(tensorName);
            rootNames.emplace_back(tensorName);
        }
    }

    static void AddByFields(const std::vector<std::string> &name,
                            const Utility::ordered_json &originJson,
                            Utility::ordered_json &newJson) {
        for (const auto &fieldName : name) {
            if (originJson.contains(fieldName)) {
                newJson[fieldName] = originJson[fieldName];
            } else {
                LOG_ERROR << fieldName << " not found in graph.";
                return;
            }
        }
    }

    static void ModifyRootNodes(Utility::ordered_json &newJson,
                                std::vector<std::string> &rootNames,
                                const Utility::ordered_json &originJson) {
        std::string opName = originJson["opName"].get<std::string>();
        uint32_t inTensorNum = originJson["inTensorNum"].get<uint32_t>();
        uint32_t outTensorNum = originJson["outTensorNum"].get<uint32_t>();
        uint32_t internalTensorNum = originJson.value("internalTensorNum", 0);

        AddTensors(newJson, rootNames, opName, "input", "inTensors", inTensorNum);
        LOG_DEBUG << "Last inTensors: " << (rootNames.empty() ? "" : rootNames.back());
        AddTensors(newJson, rootNames, opName, "output", "outTensors", outTensorNum);
        LOG_DEBUG << "Last outTensors: " << (rootNames.empty() ? "" : rootNames.back());
        AddTensors(newJson, rootNames, opName, "internal", "internalTensors", internalTensorNum);
        LOG_DEBUG << "Last internalTensors: " << (rootNames.empty() ? "" : rootNames.back());
    }

    static void ProcessTensorIds(const Utility::ordered_json &tensorIds,
                                 const std::vector<std::string> &sourceTensorList,
                                 std::vector<std::string> &tensorNameList,
                                 Utility::ordered_json &tensorContainer,
                                 const std::string &opName,
                                 const std::string &field) {
        for (const auto &item : tensorIds) {
            uint32_t index = item.get<uint32_t>();
            if (index >= sourceTensorList.size()) {
                LOG_ERROR << field << " index out of range for op: " << opName;
                return;
            }
            const auto &tensorName = sourceTensorList[index];
            tensorContainer[field].emplace_back(tensorName);
            tensorNameList.emplace_back(tensorName);
        }
    }

    static void DfsToModifyGraphTensors(Utility::ordered_json &curNodeToSave,
                                        const std::vector<std::string> &fatherNodeTensorNameList,
                                        const Utility::ordered_json &curNodeInput,
                                        uint32_t curDeep = 0) {
        if (curDeep >= g_maxDeep) {
            LOG_ERROR << "Function " + std::string(__func__) + " has been terminated due to max depth.";
            throw Utility::MsprobeException("Exceeded maximum recursion depth of " + std::to_string(g_maxDeep));
        }

        const std::string opName = curNodeInput["opName"].get<std::string>();
        curNodeToSave["opName"] = opName;
        curNodeToSave["opType"] = curNodeInput["opType"];
        curNodeToSave["param"] = curNodeInput["param"];

        std::vector<std::string> curNodeTensorNameList;
        // Process the input tensor.
        ProcessTensorIds(curNodeInput["inTensorIds"],
                         fatherNodeTensorNameList,
                         curNodeTensorNameList,
                         curNodeToSave,
                         opName,
                         "inTensors");
        // Process the output tensor.
        ProcessTensorIds(curNodeInput["outTensorIds"],
                         fatherNodeTensorNameList,
                         curNodeTensorNameList,
                         curNodeToSave,
                         opName,
                         "outTensors");

        uint32_t internalTensorNum = curNodeInput.value("internalTensorNum", 0U);
        for (uint32_t i = 0; i < internalTensorNum; ++i) {
            std::string tensorName = opName + "_internal_" + std::to_string(i);
            curNodeToSave["internalTensors"].emplace_back(tensorName);
            curNodeTensorNameList.emplace_back(tensorName);
        }

        if (curNodeInput.contains("nodes")) {
            for (const auto &childNodeInput : curNodeInput["nodes"]) {
                Utility::ordered_json childNodeToSave;
                DfsToModifyGraphTensors(childNodeToSave, curNodeTensorNameList, childNodeInput, curDeep + 1);
                curNodeToSave["nodes"].emplace_back(childNodeToSave);
            }
        }
    }

    static void ProcessChildNodes(Utility::ordered_json &newJson,
                                  const std::vector<std::string> &tensorNameList,
                                  const Utility::ordered_json &graphJson) {
        if (graphJson.find("nodes") != graphJson.end()) {
            for (const auto &childNodeInput : graphJson["nodes"]) {
                Utility::ordered_json childNodeToSave;
                try {
                    DfsToModifyGraphTensors(childNodeToSave, tensorNameList, childNodeInput);
                } catch (const std::exception &e) {
                    LOG_ERROR << "An unexpected error occurred: " << e.what();
                    return;
                }
                newJson["nodes"].emplace_back(childNodeToSave);
            }
        }
    }

    void CheckInputValid(const std::string &opName, const Utility::ordered_json &graphJson) {
        bool flag = Kit::IsValidKeys({"opName", "opType", "inTensorNum", "outTensorNum"}, graphJson);
        if (!flag) {
            return;
        }
        std::string opNameInJson = graphJson["opName"].get<std::string>();
        if (opNameInJson != opName) {
            LOG_ERROR << "opName is not in json. Currently: " << opName << " vs " << opNameInJson;
            return;
        }
    }

    void RegisterLayer(const std::string &opName, const std::string &graph) {
        g_layerGraphMap.RegisterLayerGraph(opName, graph);
    }

    Utility::ordered_json Build(const Utility::ordered_json &graphJson) {
        Utility::ordered_json graphNodeJsonToSave;
        AddByFields({"opName", "opType", "param"}, graphJson, graphNodeJsonToSave);
        std::vector<std::string> tensorNameList;
        ModifyRootNodes(graphNodeJsonToSave, tensorNameList, graphJson);
        ProcessChildNodes(graphNodeJsonToSave, tensorNameList, graphJson);
        return graphNodeJsonToSave;
    }

    bool IsRegisterModel(const std::string &modelName) {
        return g_modelGraphMap.IsRegisterModelGraph(modelName);
    }

    void RegisterModel(const std::string &modelName, const std::string &graph) {
        g_modelGraphMap.RegisterModelGraph(modelName, graph);
    }

} // namespace GraphSpace
