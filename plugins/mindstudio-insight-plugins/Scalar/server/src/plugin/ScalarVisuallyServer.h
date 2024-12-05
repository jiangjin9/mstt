/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#ifndef BOARD_SCALARVISUALLYSERVER_H
#define BOARD_SCALARVISUALLYSERVER_H

#include <vector>
#include <string>
#include "defs/ConceptDefs.h"
#include "FileManager/FileInfoManager.h"
#include "GraphManager/GraphManager.h"
#include "FileManager/FileWatcherFactory.h"
#include "ParserFactory.h"
#include "Logger.h"
#include "Util/ScalaryProtocolUtil.h"

using namespace Insight;
namespace Insight::Scalar {
using namespace GraphOp;
using namespace Protocol;

class ScalarVisuallyServer {
public:
    static ScalarVisuallyServer &Instance() {
        static ScalarVisuallyServer instance;
        return instance;
    }

    ~ScalarVisuallyServer() = default;
    // 文件增删改查
    std::shared_ptr<FileInfo::FileInfo> AddFile(const std::string &file);
    bool IsFileImported(std::string_view path);
    void AddFileWatch(const std::vector<std::string> &fileList);
    bool IsFileWatched(std::string &&path);
    static bool IsFileSupported(std::string_view path);
    void GetFileTags(std::set<std::string> &tags, std::string &path);
    std::unordered_map<std::string, std::set<std::string> > GetCreatedFileGroupByDir();


    // 文件更新
    void OnFileDataUpdate(std::string &&dir, std::string &&fileName);
    void OnFileCreate(std::string &&dir, std::string &&fileName);
    std::shared_ptr<Parser::FileParser> GetFileParser(ParseDataType type);

    // 表格数据
    std::vector<std::string> GetGraphInfo(const std::string &tag);
    std::optional<GraphData> GetGraphData(const SingleGraphReqInfo &reqInfo);
    std::unordered_map<std::string, std::vector<std::string> > GetAllGraphInfo();
    void UpdateGraph(const std::string &tag, const std::string &path, std::vector<ScalarPoint> &&data);

    void Reset();

private:
    ScalarVisuallyServer() {
        fileWatcher_ = FileWatch::FileWatcherFactory::GetFileWatcher();
        if (!fileWatcher_) {
            LOG(LogRank::Warning) << "This platform not support file realtime watch";
            return;
        }
        fileWatcher_->Init();
    };
    Scalar::FileInfo::FileInfoManager fileManager_{};
    GraphManager graphManager_{};
    std::unique_ptr<Scalar::FileWatch::FileWatcher> fileWatcher_{nullptr};
};
}

#endif //BOARD_SCALARVISUALLYSERVER_H
