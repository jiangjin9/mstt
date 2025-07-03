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

#ifndef DATA_TYPE_H
#define DATA_TYPE_H

#include <map>
#include <string>
#include <vector>

namespace Types {
    struct LayerGraphMap {
        std::map<std::string, std::string> LayerGraphMap_;
        void RegisterLayerGraph(const std::string &opName, const std::string &graph) {
            LayerGraphMap_[opName] = graph;
        };
        std::string GetLayerGraph(const std::string &opName) {
            auto it = LayerGraphMap_.find(opName);
            return (it != LayerGraphMap_.end()) ? it->second : "";
        };
    };

    struct ModelGraphMap {
        std::map<std::string, std::string> modelGraphMap_;
        bool IsRegisterModelGraph(const std::string &modelName) {
            auto it = modelGraphMap_.find(modelName);
            return (it == modelGraphMap_.end()) ? true : false;
        };
        void RegisterModelGraph(const std::string &modelName, const std::string &graph) {
            modelGraphMap_[modelName] = graph;
        };
    };

    struct TensorInfo {
        std::string format;
        std::string dtype;
        std::string dims;
        const void *hostData;
        uint64_t dataSize;
        std::string filePath;
    };

    struct TensorStats {
        std::string type;
        std::string dtype;
        std::vector<size_t> shape;
        double max;
        double min;
        double mean;
        double norm;
        std::string crc32;
    };

    struct DTypeInfo {
        uint64_t elemSize;
        std::string descrDtype;
        std::string dtypeName;
    };

    struct PathInfo {
        std::string inOut;
        std::string nodeName;
        std::string argsName;
    };

    struct ArgsDumpJsonInit {
        uint32_t bufferSize;
        std::string task;
        std::string level;
        std::string framework;
        std::string outputDir;
    };
} // namespace Types

#endif
