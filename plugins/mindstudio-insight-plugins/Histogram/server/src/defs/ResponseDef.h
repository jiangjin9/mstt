/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#ifndef RESPONSE_DEF_H
#define RESPONSE_DEF_H

#include <string>
#include <stringbuffer.h>
#include <vector>
#include <writer.h>
#include "rapidjson.h"
#include "document.h"

#include "defs/HistoConceptDefs.h"

namespace Insight::Histogram {

using allocator_t = rapidjson::Document::AllocatorType;
using document_t = rapidjson::Document;
using value_t = rapidjson::Value;
using size_type_t =rapidjson::SizeType;

struct ResponseDef {
    std::string message_;
    bool result_{true};
    int errCode_{0};
    ResponseDef() = default;
    ResponseDef(const std::string & message, bool result, int errCode) :
        message_(message), result_(result), errCode_(errCode) {}

    virtual value_t CreatDataValue(document_t::AllocatorType& allocator) {
        value_t body(rapidjson::kObjectType);
        return body;
    }

    document_t CreatBasicJson() {
        document_t document;
        document.SetObject();
        document_t::AllocatorType& allocator = document.GetAllocator();
        document.AddMember("errCode", errCode_, allocator);
        document.AddMember("msg", value_t().SetString(message_.c_str(), allocator), allocator);
        document.AddMember("result", result_, allocator);

        value_t body = CreatDataValue(allocator);
        document.AddMember("body", body, allocator);
        return document;
    }

    std::string ToJsonString()
    {
        document_t document = CreatBasicJson();
        // json 转换成string格式
        rapidjson::StringBuffer buffer;
        rapidjson::Writer<rapidjson::StringBuffer> writer(buffer);
        document.Accept(writer);

        std::string jsonString = buffer.GetString();
        return jsonString;
    }
    virtual ~ResponseDef() = default;
};

struct ImportResponse : public ResponseDef {
    ImportResponse() = default;
    explicit  ImportResponse(const std::map<std::string, std::set<std::string>> &filePathToTags) : filePathToTags_(filePathToTags) {}
    ImportResponse(const std::string & message, bool result, int errCode, const std::map<std::string, std::set<std::string>> &filePathToTags) :
        ResponseDef(message, result, errCode), filePathToTags_(filePathToTags) {}
    std::map<std::string, std::set<std::string>> filePathToTags_; 
    // 数据转换成json格式，返回给前端
    value_t CreatDataValue(document_t::AllocatorType& allocator) override
    {
        value_t data(rapidjson::kArrayType);
        for (const auto& [filePath, tags] : filePathToTags_) {
            // filepath是一个json对象
            value_t entry(rapidjson::kObjectType);
            entry.AddMember("filePath", value_t().SetString(filePath.c_str(), allocator), allocator);
            // tags是一个集合，新建一个数组对象
            value_t tagList(rapidjson::kArrayType);
            for (const auto& tag : tags) {
                tagList.PushBack(value_t().SetString(tag.c_str(), allocator), allocator);
            }
            entry.AddMember("tagList", tagList, allocator);
            data.PushBack(entry, allocator);
        }
        value_t body(rapidjson::kObjectType);
        body.AddMember("data", data, allocator);
        return body;
    }
};

// 获取采集路径下的新增文件，request的时候不需要参数
struct GetNewFilesResponse : public ResponseDef {
    std::vector<std::string> filePaths_;
    GetNewFilesResponse() = default;
    explicit GetNewFilesResponse(const std::vector<std::string> &filePaths) : filePaths_(filePaths) {}
    GetNewFilesResponse(const std::string & message, bool result, int errCode,
        const std::vector<std::string> &filePaths) : ResponseDef(message, result, errCode), filePaths_(filePaths) {}
    // 数据转换成json格式，返回给前端
    value_t CreatDataValue(document_t::AllocatorType& allocator) override
    {
        value_t data(rapidjson::kArrayType);
        for (const auto& filePath: filePaths_) {
            data.PushBack(value_t().SetString(filePath.c_str(), allocator), allocator);
        }
        value_t body(rapidjson::kObjectType);
        body.AddMember("data", data, allocator);
        return body;
    }
};

// 返回数据按照文件 - tag - 直方图的形式
struct GetHistoDataResponse : public ResponseDef{
    std::map<std::string, std::map<std::string, HistogramGraph>> filePathToInfo_;
    std::map<std::string, std::vector<std::string>> filePathToNewTags_;
    GetHistoDataResponse() = default;
    explicit GetHistoDataResponse(const std::map<std::string, std::map<std::string, HistogramGraph>> &filePathToInfo,
                                  const std::map<std::string, std::vector<std::string>> &filePathToNewTags) :
        filePathToInfo_(filePathToInfo), filePathToNewTags_(filePathToNewTags) {}
    GetHistoDataResponse(const std::string & message, bool result, int errCode,
        const std::map<std::string, std::map<std::string, HistogramGraph>> &filePathToInfo,
        const std::map<std::string, std::vector<std::string>> &filePathToNewTags) :
        ResponseDef(message, result, errCode), filePathToInfo_(filePathToInfo),
        filePathToNewTags_(filePathToNewTags) {}
    // 数据转换成json格式，返回给前端
    value_t CreatDataValue(document_t::AllocatorType& allocator) override
    {
        value_t data(rapidjson::kArrayType);
        for (const auto& filePair: filePathToInfo_) {
            for (const auto& tagPair: filePair.second) {
                value_t filetagHisto(rapidjson::kObjectType);
                filetagHisto.AddMember("filePath", value_t().SetString(filePair.first.c_str(), allocator), allocator);
                filetagHisto.AddMember("tag", value_t().SetString(tagPair.first.c_str(), allocator), allocator);
                HistogramGraph histogram = tagPair.second;
                filetagHisto.AddMember("histogramGraph", histogram.CreatHistogramValue(allocator), allocator);

                data.PushBack(filetagHisto, allocator);
            }
        }

        value_t newTags(rapidjson::kArrayType);
        for (const auto& [filePath, tags] : filePathToNewTags_) {
            // filepath是一个json对象
            value_t entry(rapidjson::kObjectType);
            entry.AddMember("filePath", value_t().SetString(filePath.c_str(), allocator), allocator);
            // tags是一个集合，新建一个数组对象
            value_t tagList(rapidjson::kArrayType);
            for (const auto& tag : tags) {
                tagList.PushBack(value_t().SetString(tag.c_str(), allocator), allocator);
            }
            entry.AddMember("tagList", tagList, allocator);
            newTags.PushBack(entry, allocator);
        }
        value_t body(rapidjson::kObjectType);
        body.AddMember("data", data, allocator);
        body.AddMember("newTags", newTags, allocator);
        return body;
    }
};

}
#endif //RESPONSE_DEF_H
