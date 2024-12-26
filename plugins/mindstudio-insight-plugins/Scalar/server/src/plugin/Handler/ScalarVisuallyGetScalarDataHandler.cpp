/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyGetScalarDataHandler.h"
#include <cmath>
#include "Logger.h"
#include "ScalarVisuallyServer.h"

using namespace Insight::Scalar;
using namespace Insight::Scalar::Protocol;

bool ScalarVisuallyGetScalarDataHandler::run(std::string_view data, std::string &resultStr) {
    resultStr = GetBasicResponse();
    std::string errMsg;
    GetScalarDataRequest request;
    if (auto errCode = ParseRequestFromJson(data, request, errMsg); errCode != ErrCode::OK) {
        LOG(LogRank::Error) << "Invalid request, error:" << errMsg;
        SetResponseError(errCode, errMsg, resultStr);
        return false;
    }

    std::vector<GraphData> responseData;
    for (const auto &graph: request.data_) {
        std::optional<GraphData> grahData = ScalarVisuallyServer::Instance().GetGraphData(graph);
        if (!grahData.has_value()) {
            LOG(LogRank::Warning) << "No data in graph, tag=" << graph.tag_ << ",file=" << graph.file_ << "offset="
                                  << graph.offset_;
            continue;
        }
        responseData.emplace_back(std::move(grahData.value()));
    }
    SetResponse(std::move(responseData), resultStr);
    return true;
}

bool ScalarVisuallyGetScalarDataHandler::CheckParamValid(const document_t &request) {
    if (!request.HasMember("graphList") || !request["graphList"].IsArray()) {
        return false;
    }
    return std::all_of(request["graphList"].Begin(), request["graphList"].End(), [](const auto &item) {
        if (!item.HasMember("tag") || !item["tag"].IsString()) {
            return false;
        }
        if (!item.HasMember("file") || !item["file"].IsString()) {
            return false;
        }
        if (!item.HasMember("offset") || !item["offset"].IsUint64()) {
            return false;
        }
        if (!item.HasMember("sampleAlgorithm") || !item["sampleAlgorithm"].IsString()) {
            return false;
        }
        if (!item.HasMember("sampleOffset") || !item["sampleOffset"].IsUint64()) {
            return false;
        }
        if (!item.HasMember("sampleWeight") || !item["sampleWeight"].IsNumber()) {
            return false;
        }
        return true;
    });
}

void ScalarVisuallyGetScalarDataHandler::SetResponse(std::vector<GraphData> &&responseData,
                                                     std::string &resultStr) {
    document_t document = ParseJsonToStr(resultStr);
    auto &allocator = document.GetAllocator();
    json data(rapidjson::kArrayType);
    for (auto &graphData: responseData) {
        json graph(rapidjson::kObjectType);
        AddJsonMember(graph, "tag", graphData.tag_, allocator);
        AddJsonMember(graph, "file", graphData.filePath_, allocator);
        json graphDatas(rapidjson::kArrayType);
        for (auto &point: graphData.graphData_) {
            json scalar(rapidjson::kObjectType);
            AddJsonMember(scalar, "step", point.step_, allocator);
            // process float Value Nan and Inf
            if (std::isnan(point.value_) || std::isinf(point.value_)) {
                AddJsonMember(scalar, "value", std::to_string(point.value_), allocator);
            } else {
                AddJsonMember(scalar, "value", point.value_, allocator);
            }
            graphDatas.PushBack(scalar, allocator);
        }
        AddJsonMember(graph, "points", graphDatas, allocator);
        json sampledDatas(rapidjson::kArrayType);
        for (auto &samplePoint: graphData.graphSampledData_) {
            json scalar(rapidjson::kObjectType);
            AddJsonMember(scalar, "step", samplePoint.step_, allocator);
            // process float Value Nan and Inf
            if (std::isnan(samplePoint.value_) || std::isinf(samplePoint.value_)) {
                AddJsonMember(scalar, "value", std::to_string(samplePoint.value_), allocator);
            } else {
                AddJsonMember(scalar, "value", samplePoint.value_, allocator);
            }
            sampledDatas.PushBack(scalar, allocator);
        }
        AddJsonMember(graph, "sampledPoints", sampledDatas, allocator);
        data.PushBack(graph, allocator);
    }
    AddJsonMember(document["body"], "data", data, allocator);
    resultStr = DumpJsonToStr(document);
}

ErrCode ScalarVisuallyGetScalarDataHandler::ParseRequestFromJson(std::string_view data,
                                                                 GetScalarDataRequest &request,
                                                                 std::string &errMsg) {
    std::string parseErr;
    std::optional<document_t> document = TryParseJson<rapidjson::ParseFlag::kParseDefaultFlags>(data, parseErr);
    if (!document.has_value()) {
        errMsg = "Invalid request json, err:" + parseErr;
        return ErrCode::INVALID_REQUEST_JSON;
    }
    if (!CheckParamValid(document.value())) {
        errMsg = "Invalid request param";
        return ErrCode::REQUEST_INVALID_PARAM;
    }
    const json &graphList = document.value()["graphList"];
    std::for_each(graphList.Begin(), graphList.End(), [&request](const json &graph) {
        SingleGraphReqInfo temp;
        temp.tag_ = graph["tag"].GetString();
        temp.file_ = graph["file"].GetString();
        temp.offset_ = graph["offset"].GetUint64();
        temp.sampleAlgorithm_ = graph["sampleAlgorithm"].GetString();
        temp.sampleOffset_ = graph["sampleOffset"].GetUint64();
        temp.sampleWeight_ = graph["sampleWeight"].GetFloat();
        request.data_.emplace_back(std::move(temp));
    });
    return ErrCode::OK;
}

bool ScalarVisuallyServer::IsFileWatched(std::string &&path) {
    return !(fileManager_.GetFileInfo(path) == nullptr);
}

void ScalarVisuallyServer::GetFileTags(std::set<std::string> &tags, std::string &path) {
    return graphManager_.GetFileTags(path, tags);
}
