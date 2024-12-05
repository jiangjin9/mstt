/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyServer.h"
#include <algorithm>
#include "Logger.h"
#include "FileManager/FileInfoManager.h"

using namespace Insight::Scalar;

bool ScalarVisuallyServer::IsFileImported(std::string_view path) {
    auto fileInfo = fileManager_.GetFileInfo(path);
    if (fileInfo == nullptr) {
        return false;
    }
    if (!fileInfo->imported_) {
        return false;
    }
    return true;
}

void ScalarVisuallyServer::OnFileDataUpdate(std::string &&dir, std::string &&fileName) {
    std::string filePath = dir + "/" + fileName;
    std::shared_ptr<FileInfo::FileInfo> file = fileManager_.GetFileInfo(filePath);
    if (file == nullptr) {
        return;
    }
    auto parser = GetFileParser(file->parseDataType_);
    if (!parser) {
        return;
    }
    std::map<std::string, std::vector<ScalarPoint>> data = parser->ParserData(filePath, file->offSet_);
    for (auto &[tag, points]: data) {
        graphManager_.UpdateGraphData(tag, filePath, std::move(points));
    }
    if (!data.empty() && file->empty_) {
        ScalarVisuallyServer::Instance().OnFileCreate(std::move(dir), std::move(fileName));
        file->empty_ = false;
    }
}

bool ScalarVisuallyServer::IsFileSupported(std::string_view path) {
    return FileInfo::FileInfoManager::IsFileSupported(path);
}

std::shared_ptr<FileInfo::FileInfo> ScalarVisuallyServer::AddFile(const std::string &file) {
    ParseDataType type = FileInfo::FileInfoManager::GetFileType(file);
    return fileManager_.AddFile(file, type);
}

void ScalarVisuallyServer::OnFileCreate(std::string &&dir, std::string &&fileName) {
    fileManager_.OnFileCreate(std::move(dir), std::move(fileName));
}

std::shared_ptr<Parser::FileParser> ScalarVisuallyServer::GetFileParser(ParseDataType type) {
    return Parser::ParserFactory::Instance().CreateFileParse(type);
}

void ScalarVisuallyServer::Reset() {
    fileManager_.Reset();
    graphManager_.Reset();
    fileWatcher_->Reset();
}

void
ScalarVisuallyServer::UpdateGraph(const std::string &tag, const std::string &path, std::vector<ScalarPoint> &&data) {
    graphManager_.UpdateGraphData(tag, path, std::move(data));
}

std::vector<std::string> ScalarVisuallyServer::GetGraphInfo(const std::string &tag) {
    std::vector<std::string> res;
    auto graph = graphManager_.GetGraph(tag);
    if (graph == nullptr) {
        LOG(LogRank::Error) << "Graph not exit, tag=" << tag;
        return res;
    }
    return graph->GetDataFiles();
}

std::unordered_map<std::string, std::vector<std::string>> ScalarVisuallyServer::GetAllGraphInfo() {
    return graphManager_.GetAllGraphInfo();
}

std::optional<GraphData> ScalarVisuallyServer::GetGraphData(const SingleGraphReqInfo &reqInfo) {
    return graphManager_.GetGraphData(reqInfo);
}

void ScalarVisuallyServer::AddFileWatch(const std::vector<std::string> &fileList) {

    fileWatcher_->AddWatchPath(fileList);
}

std::unordered_map<std::string, std::set<std::string>> ScalarVisuallyServer::GetCreatedFileGroupByDir() {
    return fileManager_.GetCreatedFileGroupByDir();
}

