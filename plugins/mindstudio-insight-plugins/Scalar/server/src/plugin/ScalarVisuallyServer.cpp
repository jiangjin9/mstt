/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyServer.h"
#include <algorithm>
#include <future>
#include <numeric>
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
    std::shared_ptr<FileInfo::File> file = fileManager_.GetFileInfo(filePath);
    if (file == nullptr) {
        return;
    }
    auto parser = GetFileParser(file->parseDataType_);
    if (!parser) {
        return;
    }
    bool empty = parser->ParserData(filePath, file->offSet_);

    if (!empty && file->empty_) {
        ScalarVisuallyServer::Instance().OnFileCreate(std::move(dir), std::move(fileName));
        file->empty_ = false;
    }
}

bool ScalarVisuallyServer::IsFileSupported(std::string_view path) {
    return FileInfo::FileInfoManager::IsFileSupported(path);
}

std::shared_ptr<FileInfo::File> ScalarVisuallyServer::AddFile(const std::string &file)
{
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

std::string ScalarVisuallyServer::GetProjectName()
{
    static uint64_t projectId = 0;
    return std::to_string(projectId++);
}

bool ScalarVisuallyServer::AddParseTask(const std::string &projectName, std::vector<std::string> fileList)
{
    std::vector<std::shared_ptr<FileInfo::File>> fileInfos;
    std::for_each(fileList.begin(), fileList.end(), [&fileInfos](const std::string &filePath) {
        if (ScalarVisuallyServer::Instance().IsFileImported(filePath)) {
            return;
        }
        auto fileInfo = ScalarVisuallyServer::Instance().AddFile(filePath);
        fileInfos.push_back(fileInfo);
    });
    // calculate total data size for calculate percent
    ParseState &s = parseStateMap_[projectName];
    s.dataSize_ = std::accumulate(fileInfos.begin(), fileInfos.end(), static_cast<uint64_t >(0),
                                  [](int acc, const std::shared_ptr<FileInfo::File> &fileInfo) {
                                      return acc + fs::file_size(fileInfo->filePath_);
                                  });

    // add parsed thread
    std::for_each(fileInfos.begin(), fileInfos.end(),
                  [this, &projectName](const std::shared_ptr<FileInfo::File> &fileInfo) {
                      auto parser = this->GetFileParser(fileInfo->parseDataType_);
                      if (parser == nullptr) {
                          return;
                      }
                      ParseState &state = parseStateMap_[projectName];
                      auto future = threadPool_->enqueue([this, parser, fileInfo]() {
                          return parser->ParserData(fileInfo->filePath_, fileInfo->offSet_);
                      });
                      state.parsedResults_.emplace_back(std::move(future));
                  });
    return true;
}

void ScalarVisuallyServer::parseWatcher()
{
    for (;;) {
        // lock here, in case other thread delete parseState while use iter list
        std::shared_lock<std::shared_mutex> lock(parseMutex_);
        for (auto &[projectName, state]: this->parseStateMap_) {
            // reduce
            if (state.IsFinish()) {
                continue;
            }
            // check future get value
            if (std::all_of(state.parsedResults_.begin(), state.parsedResults_.end(), [](auto &future) {
                return future.wait_for(std::chrono::seconds(0)) == std::future_status::ready;
            })) {
                state.finish_ = true;
                state.percent_ = 100;
                continue;
            }
            // update percent
            uint64_t parsedDataSize = 0;
            std::for_each(state.fileInfos_.begin(), state.fileInfos_.end(), [&parsedDataSize](const auto &fileInfo) {
                parsedDataSize += fileInfo->offSet_;
            });
            state.percent_ = std::min(static_cast<uint32_t >(100),
                                      static_cast<uint32_t>((parsedDataSize / state.dataSize_) * 100 ));

        }
    }
}

std::pair<bool, uint32_t> ScalarVisuallyServer::GetProjectParseStatus(const std::string &projectName)
{
    std::shared_lock<std::shared_mutex> lock(parseMutex_);
    ParseState &s = parseStateMap_[projectName];
    return {s.IsFinish(), s.percent_};
}

bool ScalarVisuallyServer::IsIncremental(const std::string &filePath, const std::string &tag)
{
    // check whether new tag
    auto graph = graphManager_.GetGraph(tag);
    if (graph == nullptr) {
        return true;
    }
    // check whether new file
    if (!graph->InnerFile(filePath)) {
        return true;
    }
    return false;
}

void ScalarVisuallyServer::AddIncremental(const std::string &filePath, const std::string &tag)
{
    std::unique_lock<std::mutex> lock(incrementalMutex_);
    incrementalTag_[tag].insert(filePath);
}

std::unordered_map<std::string, std::set<std::string>> ScalarVisuallyServer::GetIncremental()
{
    std::unordered_map<std::string, std::set<std::string>> res;
    std::unique_lock lock(incrementalMutex_);
    res = std::move(incrementalTag_);  // stolen the data first,
    incrementalTag_ = std::unordered_map<std::string, std::set<std::string>>();
    return res;
}
