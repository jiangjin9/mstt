/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#include <algorithm>
#include <optional>
#include "Logger.h"
#include "SamplerFactory.h"
#include "Util/ScalaryProtocolUtil.h"
#include "GraphManager.h"

using namespace Insight::Scalar::GraphOp;
using namespace Insight;
using namespace Protocol;

constexpr uint64_t MAX_POINT_PER_REQUEST = 30000;  // avoid frontend performance problem, not pull data in one request
std::optional<GraphData>
Graph::GetFileData(const std::string &file, uint64_t offset, uint64_t sampleOffset,
                   std::unique_ptr<Sample::SampleParam> sampleParam) {
    GraphData data;
    data.tag_ = tag_;
    data.filePath_ = file;
    if (!InnerFile(file)) {
        return data;
    }
    auto &dataSrc = dataMap_[file];
    offset = offset > dataSrc.size() ? dataSrc.size() : offset;
    auto end = dataSrc.begin();
    if (offset + MAX_POINT_PER_REQUEST > dataSrc.size()) {
        end = dataSrc.end();
    } else {
        end = end + offset + MAX_POINT_PER_REQUEST - 1;
    }
    std::copy(dataSrc.begin() + static_cast<int64_t>(offset), end, std::back_inserter(data.graphData_));
    if (!sampleParam->algorithm_.empty()) {
        UpdateSample(file, std::move(sampleParam));
        GetSampledData(file, sampleOffset, data);
    }
    return data;
}

void Graph::UpdateData(const std::string &file, std::vector<ScalarPoint> &&data) {
    if (!InnerFile(file)) {
        dataFiles_.insert(file);
        dataMap_[file].clear();
    }
    auto &dst = dataMap_[file];
    std::move(data.begin(), data.end(), std::back_inserter(dst));
}

bool Graph::InnerFile(const std::string &file) {
    return dataFiles_.count(file) != 0;
}

std::vector<std::string> Graph::GetDataFiles() {
    std::vector<std::string> res;
    std::copy(dataFiles_.begin(), dataFiles_.end(), std::back_inserter(res));
    return res;
}

void Graph::UpdateSample(const std::string &file, std::unique_ptr<Sample::SampleParam> sampleParam) {
    if (sampleParam == nullptr || sampleParam->algorithm_.empty()) {
        return;
    }
    // init or different sampler
    if (samplers_.find(file) == samplers_.end() || samplers_.at(file)->GetAlgorithm() != sampleParam->algorithm_) {
        auto sampler = SampleFactory::Instance().GetSampler(sampleParam->algorithm_);
        sampler->SetSampleParam(std::move(sampleParam));
        samplers_[file] = std::move(sampler);
        return;
    }
    // replace, here no data race
    if (!samplers_.at(file)->IsSameParam(sampleParam.get())) {
        samplers_.at(file)->SetSampleParam(std::move(sampleParam));
    }
}

void Graph::GetSampledData(const std::string &file, uint64_t sampleOffset, GraphData &data) {
    auto &dataSrc = dataMap_[file];
    auto samplerPtr = GetSampler(file);
    if (samplerPtr == nullptr) {
        return;
    }
    data.graphSampledData_ = std::move(samplerPtr->Sample(dataSrc, sampleOffset, -1));
}

Sample::SamplerBase *Graph::GetSampler(const std::string &file) {
    if (samplers_.find(file) != samplers_.end()) {
        return samplers_[file].get();
    }
    return nullptr;
}

std::optional<GraphData> GraphManager::GetGraphData(const SingleGraphReqInfo &reqInfo) {
    if (!GraphExits(reqInfo.tag_)) {
        LOG(LogRank::Error) << "Get data failed, no such graph, tag:" << reqInfo.tag_;
        return std::nullopt;
    }
    auto graph = GetGraph(reqInfo.tag_);
    return graph->GetFileData(reqInfo.file_, reqInfo.offset_, reqInfo.sampleOffset_,
                              std::make_unique<SampleParam>(reqInfo.sampleAlgorithm_, reqInfo.sampleWeight_));
}

void GraphManager::UpdateGraphData(const std::string &tag, const std::string &file, std::vector<ScalarPoint> &&data) {
    if (!GraphExits(tag)) {
        auto graph = std::make_shared<Graph>(tag);
        graphs_.emplace(tag, graph);
    }
    std::shared_ptr<Graph> graph = GetGraph(tag);
    if (graph) {
        return graph->UpdateData(file, std::move(data));
    }
}

std::shared_ptr<Graph> GraphManager::GetGraph(const std::string &tag) {
    if (!GraphExits(tag)) {
        return nullptr;
    }
    return graphs_.at(tag);
}

bool GraphManager::GraphExits(const std::string &tag) {
    return graphs_.find(tag) != graphs_.end();
}

void GraphManager::Reset() {
    graphs_.clear();
}

std::unordered_map<std::string, std::vector<std::string>> GraphManager::GetAllGraphInfo() {
    std::unordered_map<std::string, std::vector<std::string>> res;
    for (const auto &[tag, graph]: graphs_) {
        res[tag] = graph->GetDataFiles();
    }
    return res;
}

void GraphManager::GetFileTags(std::string &path, std::set<std::string> &tags) {
    for (auto &[tag, graph]: graphs_) {
        if (graph->InnerFile(path)) {
            tags.insert(tag);
        }
    }
}
