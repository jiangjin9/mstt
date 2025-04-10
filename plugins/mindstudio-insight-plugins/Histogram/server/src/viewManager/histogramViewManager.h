/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef BOARD_HISTOGRAM_VIEW_MANAGER_H
#define BOARD_HISTOGRAM_VIEW_MANAGER_H

#include <vector>
#include <string>
#include <unordered_map>
#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else

#include <experimental/filesystem>

namespace fs = std::experimental::filesystem;
#endif

#include "ViewFile.h"
#include "FileMonitor.h"

namespace Insight::Histogram {
// 在界面上呈现的文件数据
struct ViewFileInfo {
    // 界面上已解析文件的偏移量，主要用来在文件有变更时做追加
    uint64_t offset_{0};
    // 该文件的tag数据
    std::vector<std::string> tags_;
    // 解析之后的直方图数据，tag - HistogramLines的映射形式，有新增则追加
    std::map<std::string, HistogramGraph> tagTohistoGraph_;
    // 上一次的请求时的tag位置
    int lastTagSize_{0};

    ViewFileInfo() = default;
    ViewFileInfo(uint64_t offset, std::set<std::string> tags,
                std::map<std::string, HistogramGraph> tagTohistoGraph) :
                offset_(offset), tagTohistoGraph_(tagTohistoGraph) {
        tags_.clear();
        tags_.reserve(tags.size());
        std::copy(tags.begin(), tags.end(), std::back_inserter(tags_));
    }

    void Update(uint64_t offset, std::set<std::string> curentTags,
                std::map<std::string, HistogramGraph> tagTohistoGraph) {
        // 偏移量需要更新
        offset_ = offset;
        // 把新增的tag添加在tags_的后面
        for (const auto& tag : curentTags) {
            if (std::find(tags_.begin(), tags_.end(), tag) == tags_.end()) {
                tags_.push_back(tag);
            }
        }
        // 对获取到的数据更新
        for (auto tagPair : tagTohistoGraph) {
            // 没有就重新加一个
            if (tagTohistoGraph_.count(tagPair.first) == 0) {
                tagTohistoGraph_[tagPair.first] = tagPair.second;
            } else {
                tagTohistoGraph_[tagPair.first].MergeData(tagPair.second);
            }
        }
    }

    std::vector<std::string> GetNewTags() {
        // 从上一次索引的下一个开始的，就是最新的数据
        int idx = lastTagSize_;
        if (idx < 0 || idx >= tagTohistoGraph_.size()) {
            return {};
        }
        // 更新索引
        lastTagSize_ = tags_.size();
        return std::vector<std::string>(tags_.begin() + idx, tags_.end());
    }
};

class HistogramViewManager {
public:
    // 开启文件监控，监控新增文件以及有变更的文件
    HistogramViewManager(const HistogramViewManager&) = delete;
    HistogramViewManager& operator=(const HistogramViewManager&) = delete;
    HistogramViewManager(HistogramViewManager &&) = delete;
    static HistogramViewManager& getInstance()
    {
        static HistogramViewManager instance;
        return instance;
    }

    void SetViewFileList(const std::string &filePath, uint64_t offset, std::set<std::string> tags,
                         std::map<std::string, HistogramGraph> tagTohistoGraph)
    {
        ViewFileInfo fileInfo = ViewFileInfo(offset, tags, tagTohistoGraph);
        ViewFileList[filePath] = fileInfo;
    }
    // 根据前端请求返回需要的tag数据
    void AppendNewFileInfo(const std::string &filePath, uint64_t offset, std::set<std::string> tags,
                           std::map<std::string, HistogramGraph> newGraphs)
    {
        if (newGraphs.empty()) {
            return;
        }
        // 之前没存储过这个文件，就直接存储进来
        if (ViewFileList.find(filePath) == ViewFileList.end()) {
            SetViewFileList(filePath, offset, tags, newGraphs);
            return;
        }
        // 之前有存储过，则需要更新文件信息
        ViewFileList[filePath].Update(offset, tags, newGraphs);
    }


    uint64_t GetReaderOffsetByFilePath(const std::string &filePath) {
        if (ViewFileList.find(filePath) != ViewFileList.end()) {
            return ViewFileList[filePath].offset_;
        }
        return 0;
    }
    std::map<std::string, HistogramGraph> GetHistoInfoByFilePath(const std::string &filePath) {
        std::map<std::string, HistogramGraph> info;
        if (ViewFileList.find(filePath) != ViewFileList.end()) {
            return ViewFileList[filePath].tagTohistoGraph_;
        }
        return info;
    }

    std::vector<std::string> GetNewTagsByFilePath(const std::string &filePath) {
        if (ViewFileList.find(filePath) != ViewFileList.end()) {
            return ViewFileList[filePath].GetNewTags();
        }
        return {};
    }
    // 文件监控相关操作
    void StartFileWatch(const std::string &rootPath) {
        // 启动文件监控线程
        fileMonitor.StartMonitoring(rootPath);
    }
    void StopFileWatch() {
        fileMonitor.StopMonitoring();
    }
    std::vector<std::string> GetNewFiles() {
        return fileMonitor.GetNewFiles();
    }

    // 需要新增一个清空，当import命令进来的时候这个单例要清空掉，并停止文件监控。重新开始记录
    void Reset() {
        ViewFileList.clear();
        StopFileWatch();
    }
private:
    // 私有构造函数防止实例化
    HistogramViewManager() {}
    ~HistogramViewManager() {
        StopFileWatch();
    }
    // 已经在界面呈现的文件 文件名-文件信息
    std::unordered_map<std::string, ViewFileInfo> ViewFileList;
    FileMonitor fileMonitor;
};

} // Histo
#endif //BOARD_SCALARVISUALLYSERVER_H
