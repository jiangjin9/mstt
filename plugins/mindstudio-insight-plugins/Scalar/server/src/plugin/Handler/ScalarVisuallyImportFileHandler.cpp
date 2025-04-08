/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyImportFileHandler.h"
#include <algorithm>
#include <queue>
#include <tuple>
#include <climits>
#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else
#include <experimental/filesystem>
namespace fs = std::experimental::filesystem;
#endif
#include "ScalarVisuallyServer.h"
#include "Logger.h"
#include "Util/FileUtil.h"
#include "Util/ScalaryProtocolUtil.h"
using namespace Insight::Scalar;
using namespace Insight;

bool ScalarVisuallyImportFileHandler::run(std::string_view data, std::string& resultStr)
{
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
    auto& pathList = request.pathList_;
    for (const auto& path : pathList) {
        if (auto [valid, msg] = ImportPathValid(path); !valid) {
            SetResponseError(ErrCode::INVALID_PATH, msg, resultStr);
            return false;
        }
    }
    std::string projectName = ScalarVisuallyServer::GetProjectName();
    std::for_each(pathList.begin(), pathList.end(), [](const std::string& filePath) {
        if (fs::is_directory(filePath)) {
            ScalarVisuallyServer::Instance().AddImportedDir(filePath);
        } else {
            ScalarVisuallyServer::Instance().AddImportedDir(fs::path(filePath).parent_path().string());
        }
    });
    // get all file which need to be import
    std::vector<std::string> importFiles = GetImportFiles(pathList);
    ScalarVisuallyServer::Instance().AddFileWatch(importFiles);
    ScalarVisuallyServer::Instance().AddParseTask(projectName, importFiles);
    SetResponse(projectName, resultStr);
    return true;
}

std::tuple<bool, std::string> ScalarVisuallyImportFileHandler::ImportPathValid(std::string_view path)
{
    // 文件读入的统一入口，所以校验逻辑也放在这里
    if (path.empty()) {
        LOG(LogRank::Info) << "path is empty.Path:"<<path;
        return {false, "Empty path"};
    }
    std::string realpath = fs::absolute(path);
    // 检查路径长度
    if (realpath.size() > PATH_MAX) {
        LOG(LogRank::Warning) << "Path length exceed the limit.Path:"<<path;
        return {false, "Path length exceed limit"};
    }
    // 检查非法字符
    if (FileUtil::CheckPathInvalidChar(realpath)) {
        LOG(LogRank::Warning) << "Path contains invalid char.Path:"<<path;
        return {false, "Path contains invalid char"};
    }
    // 检查软连接
    if (fs::is_symlink(realpath)) {
        LOG(LogRank::Warning) << "Symlink path is not allowed.Path:"<<path;
        return {false, "Symlink path is not allowed"};
    }
    if (!fs::exists(path)) {
        LOG(LogRank::Warning) << "Path not exist";
        return {false, "Path not exist"};
    }
    if (!fs::is_regular_file(path) && !fs::is_directory(path)) {
        LOG(LogRank::Info) << "Path is not a normal file or dir.Path:" << path;
        return {false, "Not normal file or dir"};
    }
    // 检查文件或目录读写权限及owner
    if (!FileUtil::CheckOwnerRead(path)) {
        LOG(LogRank::Warning) << "Path hasn't read permit.Path:"<<path;
        return {false, "Hasn't read permit"};
    }
    if (fs::is_regular_file(path) && !FileUtil::CheckPathOwner(path)) {
        LOG(LogRank::Warning) << "Path not belong current user.Path:"<<path;
        return {false, "Path not belong current user"};
    }
    return {true, ""};
}

std::vector<std::string> ScalarVisuallyImportFileHandler::GetImportFiles(std::vector<std::string>& pathList)
{
    std::vector<std::string> res;
    for (const auto& path : pathList) {
        try {
            if (fs::is_regular_file(path) && ScalarVisuallyServer::IsFileSupported(path)) {
                res.emplace_back(path);
            }
            constexpr uint32_t MAX_DEPTH = 7;
            RecursiveScanFolder(path, res, MAX_DEPTH);
        } catch (const fs::filesystem_error& e) {
            LOG(LogRank::Error) << "Cause filesystem error when import, e =" << e.what();
            continue;
        }
    }
    return res;
}

void ScalarVisuallyImportFileHandler::SetResponse(const std::string& projectName, std::string& resultStr)
{
    document_t document = ParseJsonToStr(resultStr);
    auto& allocator = document.GetAllocator();
    json& body = document["body"];
    AddJsonMember(body, "projectName", projectName, allocator);
    resultStr = DumpJsonToStr(document);
}

void ScalarVisuallyImportFileHandler::AddFileWatch(const std::string& path)
{
    if (path.empty()) {
        return;
    }
    ScalarVisuallyServer::Instance().AddFileWatch({path});
}

bool ScalarVisuallyImportFileHandler::CheckParamValid(const document_t& request)
{
    if (!request.HasMember("append") || !request["append"].IsBool()) {
        return false;
    }
    if (!request.HasMember("pathList") || !request["pathList"].IsArray()) {
        return false;
    }
    return std::all_of(request["pathList"].Begin(), request["pathList"].End(), [](const json& item) {
        return item.IsString();
    });
}

ErrCode ScalarVisuallyImportFileHandler::ParseReqeustFromJson(std::string_view data,
                                                              Insight::Scalar::ImportFileRequest& request,
                                                              std::string& errMsg)
{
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
    auto& requestJson = document.value();
    request.append_ = requestJson["append"].GetBool();
    std::transform(requestJson["pathList"].Begin(),
                   requestJson["pathList"].End(),
                   std::back_inserter(request.pathList_),
                   [](const auto& item) {
                       return std::string(item.GetString());
                   });
    return ErrCode::OK;
}

void ScalarVisuallyImportFileHandler::RecursiveScanFolder(const std::string& path,
                                                          std::vector<std::string>& fileList,
                                                          int maxDepth)
{
    if (path.empty() || maxDepth < 0) {
        return;
    }
    if (!fs::exists(path) || !fs::is_directory(path)) {
        return;
    }
    std::queue<std::tuple<std::string, int>> searchQueue;
    searchQueue.emplace(path, 0);
    while (!searchQueue.empty()) {
        auto [curPath, curDepth] = searchQueue.front();
        searchQueue.pop();
        if (curDepth == maxDepth) {
            continue;
        }
        if (!FileUtil::CheckOwnerRead(curPath)) {
            LOG(LogRank::Error) << "Cur path has no read permission";
            continue;
        }
        for (const auto& entry : fs::directory_iterator(curPath)) {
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
