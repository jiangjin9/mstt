/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyImportFileHandler.h"
#include "ScalarVisuallyServer.h"
#include "Logger.h"
#include "Util/FileUtil.h"
#include "Util/ScalaryProtocolUtil.h"
#include <algorithm>
#include <queue>
#include <tuple>

#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else

#include <experimental/filesystem>

namespace fs = std::experimental::filesystem;
#endif
using namespace Insight::Scalar;
using namespace Insight;

bool ScalarVisuallyImportFileHandler::run(std::string_view data, std::string &resultStr) {
    resultStr = GetBasicResponse();
    std::string errMsg;
    ImportFileRequest request;
    if (auto errCode = ParseReqeustFromJson(data, request, errMsg); errCode != ErrCode::OK) {
        LOG(LogRank::Error) << errMsg;
        SetResponseError(errCode, errMsg, resultStr);
        return false;
    }
    if (!request.append_) {
        ScalarVisuallyServer::Instance().Reset();
    }
    auto &pathList = request.pathList_;

    // get all file which need to be import
    std::vector<std::string> importFiles = GetImportFiles(pathList);
    // delete the invalid path
    const auto end = std::remove_if(pathList.begin(), pathList.end(), [](const auto &path) {
        return ScalarVisuallyImportFileHandler::PathInvalid(path);
    });
    pathList.erase(end);
    // import file, record the tags of parsed result
    std::set<std::string> graphTags;
    for (auto &file: importFiles) {
        HandleImportFile(std::move(file), graphTags);
    }
    SetResponse(graphTags, resultStr);
    return true;
}

bool ScalarVisuallyImportFileHandler::PathInvalid(std::string_view path) {
    if (path.empty()) {
        LOG(LogRank::Info) << "path is empty";
        return true;
    }
    if (!fs::is_regular_file(path) && !fs::is_directory(path)) {
        LOG(LogRank::Info) << "path is not a normal file or dir, path=" << path;
        return true;
    }
    return false;
}

bool ScalarVisuallyImportFileHandler::HandleImportFile(std::string &&path, std::set<std::string> &graphTags) {
    ScalarVisuallyServer &instance = ScalarVisuallyServer::Instance();
    if (instance.IsFileImported(path)) {
        LOG(LogRank::Info) << "File already imported before";
        return true;
    }
    const std::shared_ptr<FileInfo::FileInfo> fileInfo = instance.AddFile(path);
    const auto parser = instance.GetFileParser(fileInfo->parseDataType_);
    if (!parser) {
        return false;
    }
    std::map<std::string, std::vector<ScalarPoint> > parsedData = parser->ParserData(path, fileInfo->offSet_);
    if (parsedData.empty()) {
        LOG(LogRank::Error) << "File not contains data, file=" << path;
        return false;
    }
    for (auto &[tag, data]: parsedData) {
        graphTags.insert(tag);
        ScalarVisuallyServer::Instance().UpdateGraph(tag, path, std::move(data));
    }
    fileInfo->imported_ = true;
    fileInfo->empty_ = false;
    ScalarVisuallyServer::Instance().AddFileWatch({path});
    return true;
}

std::vector<std::string> ScalarVisuallyImportFileHandler::GetImportFiles(std::vector<std::string> &pathList) {
    std::vector<std::string> res;
    for (const auto &path: pathList) {
        if (!fs::is_directory(path) && ScalarVisuallyServer::IsFileSupported(path)) {
            res.emplace_back(path);
        }
        RecursiveScanFolder(path, res, 7);
    }
    return res;
}

void ScalarVisuallyImportFileHandler::SetResponse(std::set<std::string> &graphTags, std::string &resultStr) {
    document_t document = ParseJsonToStr(resultStr);
    auto &allocator = document.GetAllocator();
    json &body = document["body"];
    json data(rapidjson::kArrayType);
    for (auto &tag: graphTags) {
        std::vector<std::string> dataFiles = ScalarVisuallyServer::Instance().GetGraphInfo(tag);
        json graph(rapidjson::kObjectType);
        AddJsonMember(graph, "tag", tag, allocator);
        json fileList(rapidjson::kArrayType);
        for (const std::string &dataFile: dataFiles) {
            json file(rapidjson::kObjectType);
            AddJsonMember(file, "path", dataFile, allocator);
            AddJsonMember(file, "name", GetReadableFileName(dataFile), allocator);
            fileList.PushBack(file, allocator);
        }
        AddJsonMember(graph, "fileList", fileList, allocator);
        data.PushBack(graph, allocator);
    }
    AddJsonMember(body, "data", data, allocator);
    resultStr = DumpJsonToStr(document);
}

void ScalarVisuallyImportFileHandler::AddFileWatch(const std::string &path) {
    if (path.empty()) {
        return;
    }
    ScalarVisuallyServer::Instance().AddFileWatch({path});
}

bool ScalarVisuallyImportFileHandler::CheckParamValid(const document_t &request) {
    if (!request.HasMember("append") || !request["append"].IsBool()) {
        return false;
    }
    if (!request.HasMember("pathList") || !request["pathList"].IsArray()) {
        return false;
    }
    return std::all_of(request["pathList"].Begin(), request["pathList"].End(), [](const json &item) {
        return item.IsString();
    });
}

ErrCode ScalarVisuallyImportFileHandler::ParseReqeustFromJson(std::string_view data,
                                                              Insight::Scalar::ImportFileRequest &request,
                                                              std::string &errMsg) {
    std::string parseErr;
    std::optional<document_t> document = TryParseJson<rapidjson::ParseFlag::kParseDefaultFlags>(data, parseErr);
    if (!document.has_value()) {
        errMsg = "Invalid request json, error:" + parseErr;
        return ErrCode::INVALID_REQUEST_JSON;
    }
    if (!CheckParamValid(document.value())) {
        errMsg = "Invalid request param";
        return ErrCode::REQUEST_INVALID_PARAM;
    }
    auto &requestJson = document.value();
    request.append_ = requestJson["append"].GetBool();
    std::transform(requestJson["pathList"].Begin(),
                   requestJson["pathList"].End(),
                   std::back_inserter(request.pathList_),
                   [](const auto &item) {
                       return std::string(item.GetString());
                   });
    return ErrCode::OK;
}

void ScalarVisuallyImportFileHandler::RecursiveScanFolder(const std::string &path,
                                                          std::vector<std::string> &fileList,
                                                          int maxDepth) {
    if (path.empty() || maxDepth < 0) {
        return;
    }
    if (!fs::exists(path) || !fs::is_directory(path)) {
        return;
    }
    std::queue<std::tuple<std::string, int> > searchQueue;
    searchQueue.push({path, 0});
    while (!searchQueue.empty()) {
        auto [curPath, curDepth] = searchQueue.front();
        searchQueue.pop();
        if (curDepth == maxDepth) {
            continue;
        }
        if (auto per = fs::status(curPath).permissions(); (per & fs::perms::owner_read) == fs::perms::none) {
            LOG(LogRank::Error) << "Cur path has no read permission";
            continue;
        }
        for (const auto &entry: fs::directory_iterator(curPath)) {
            if (fs::is_directory(entry)) {
                searchQueue.emplace(entry.path().string(), curDepth + 1);
                continue;
            }
            if (fs::is_regular_file(entry) && ScalarVisuallyServer::IsFileSupported(entry.path().string())) {
                fileList.emplace_back(entry.path().string());
            }
        }
    }
}
