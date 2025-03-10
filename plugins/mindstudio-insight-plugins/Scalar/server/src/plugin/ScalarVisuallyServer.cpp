/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "ScalarVisuallyServer.h"
#include <algorithm>
#include <future>
#include <numeric>
#include "Logger.h"
#include "FileManager/FileInfoManager.h"
#include "Util/FileUtil.h"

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
    bool empty = parser->ParserData(filePath, file->offset_);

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
    incrementalTag_.clear();
    {
        std::unique_lock lock(parseMutex_);
        parseStateMap_.clear();
    }
    importedPaths_.clear();
}

void
ScalarVisuallyServer::UpdateGraph(const std::string &tag, const std::string &path, std::vector<ScalarPoint> &&data) {
    std::unique_lock lock(graphMutext_);
    graphManager_.UpdateGraphData(tag, path, std::move(data));
}

std::vector<std::string> ScalarVisuallyServer::GetGraphInfo(const std::string &tag) {
    std::unique_lock lock(graphMutext_);
    std::vector<std::string> res;
    auto graph = graphManager_.GetGraph(tag);
    if (graph == nullptr) {
        LOG(LogRank::Error) << "Graph not exit, tag=" << tag;
        return res;
    }
    return graph->GetDataFiles();
}

std::unordered_map<std::string, std::vector<std::string>> ScalarVisuallyServer::GetAllGraphInfo() {
    std::unique_lock lock(graphMutext_);
    return graphManager_.GetAllGraphInfo();
}

std::vector<ScalarPoint>
ScalarVisuallyServer::GetGraphData(const std::string &tag, const std::string &file, uint64_t offset)
{
    std::unique_lock lock(graphMutext_);
    return graphManager_.GetGraphData(tag, file, offset);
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
    std::unique_lock lock(parseMutex_);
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
    s.percent_ = 0;
    s.finish_ = false;
    // add parsed thread
    std::for_each(fileInfos.begin(), fileInfos.end(),
                  [this, &projectName](const std::shared_ptr<FileInfo::File> &fileInfo) {
                      auto parser = this->GetFileParser(fileInfo->parseDataType_);
                      if (parser == nullptr) {
                          return;
                      }
                      ParseState &state = parseStateMap_[projectName];
                      auto future = threadPool_->Submit([this, parser, fileInfo]() {
                          return parser->ParserData(fileInfo->filePath_, fileInfo->offset_);
                      });
                      state.parsedResults_.emplace(fileInfo->filePath_, std::move(future));
                      state.fileInfos_.push_back(fileInfo);
                  });
    return true;
}

bool ScalarVisuallyServer::ParseWatcher()
{
    constexpr uint32_t successPercent = 100;
    constexpr uint32_t checkInternal = 500;
    while (!stop_) {
        // lock here, in case other thread delete parseState while use iter list
        {
            std::unique_lock lock(parseMutex_);
            for (auto &[projectName, state]: this->parseStateMap_) {
                // reduce
                if (state.finish_) {
                    continue;
                }
                // check future get value
                if (std::all_of(state.parsedResults_.begin(), state.parsedResults_.end(), [](auto &it) {
                    return it.second.wait_for(std::chrono::seconds(0)) == std::future_status::ready;
                })) {
                    state.finish_ = true;
                    state.percent_ = successPercent;
                    continue;
                }
                // update percent
                uint64_t parsedDataSize = 0;
                std::for_each(state.fileInfos_.begin(), state.fileInfos_.end(),
                              [&parsedDataSize](const auto &fileInfo) {
                                  parsedDataSize += fileInfo->offset_;
                              });
                long double percent =
                        static_cast<long double>(parsedDataSize) / static_cast<long double>(state.dataSize_) * 100.0;
                state.percent_ = std::min(static_cast<uint32_t >(successPercent), static_cast<uint32_t>(percent));

            }
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(checkInternal));
    }
    return true;
}

std::tuple<std::string, bool, uint32_t> ScalarVisuallyServer::GetProjectParseStatus(const std::string &projectName)
{
    std::unique_lock lock(parseMutex_);
    if (parseStateMap_.find(projectName) == parseStateMap_.end()) {
        return {projectName, true, 100};
    }
    ParseState &s = parseStateMap_[projectName];
    bool finish = s.finish_;
    uint32_t percent = s.percent_;
    if (s.finish_) {
        parseStateMap_.erase(projectName);
    }
    return {projectName, finish, percent};
}

bool ScalarVisuallyServer::IsIncremental(const std::string &filePath, const std::string &tag)
{
    // check whether new tag
    std::unique_lock lock(graphMutext_);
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
    std::unique_lock lock(incrementalMutex_);
    constexpr uint64_t limits = 1000;
    uint64_t count = 0;
    std::unordered_map<std::string, std::set<std::string>> res;
    for (auto it = incrementalTag_.begin(); it != incrementalTag_.end();) {
        std::string tag = it->first;
        count += it->second.size();
        res.emplace(tag, std::move(it->second));
        it = incrementalTag_.erase(it);
        if (count > limits) {
            break;
        }
    }
    return res;
}

std::vector<ScalarPoint>
ScalarVisuallyServer::GetGraphSmoothingData(const std::string &tag, const std::string &file, uint64_t offset)
{
    return graphManager_.GetGraphSmoothingData(tag, file, offset);
}

void ScalarVisuallyServer::UpdateSmoothingParam(const std::string &tag, const std::string &file,
                                                std::unique_ptr<Smoothing::SmoothingParam> param)
{
    return graphManager_.UpdateGraphSmoothingParam(tag, file, std::move(param));
}

std::shared_ptr<FileInfo::File> ScalarVisuallyServer::GetFileInfo(const std::string &file)
{
    return fileManager_.GetFileInfo(file);
}

void ScalarVisuallyServer::AddImportedPath(const std::string &path)
{
    importedPaths_.insert(path);
}

std::vector<std::string> ScalarVisuallyServer::GetFileHierarchy(const std::string &path)
{
    std::vector<std::string> res;
    for (auto &prefix: importedPaths_) {
        if (path.find(prefix) == 0) {
            res = FileUtil::GetFileHierarchy(prefix, path);
            return res;
        }
    }
    return {};
}
