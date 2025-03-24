/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#include "GetHistoDataRequestHandler.h"
#include "histogramViewManager.h"
#include "histoParser/ParserFactory.h"
#include "histoParser/FileParser.h"
#include "defs/ResponseDef.h"
#include "utils/FileUtils.h"
#include "RequestDef.h"

namespace Insight::Histogram::handler {
using namespace Insight::Histogram::Parser;

    bool GetHistoDataRequestHandler::run(std::string_view data, std::string &result) {
        return HandleRequest(data, result);
    }

    bool GetHistoDataRequestHandler::HandleRequest(std::string_view data, std::string &resultStr)
    {
        GetHistoDataRequest req(data);
        std::map<std::string, std::set<std::string>> pathToTagsMap = req.filePathTotags;

        HistogramViewManager& viewManager = HistogramViewManager::getInstance();

        std::map<std::string, std::map<std::string, HistogramGraph>> filePathToInfo;
        std::map<std::string, std::vector<std::string>> filePathToNewTags;
        // 遍历请求命令里的每一个文件
        for (auto & pathToTags : pathToTagsMap) {
            std::string filePath = pathToTags.first;
            if (pathToTags.second.empty()) {
                // 这个文件路径下想要的tag 图为空，则不再往下走节省时间
                continue;
            }
            uint64_t offset = viewManager.GetReaderOffsetByFilePath(filePath);
            ParserFactory parserFactory;
            std::shared_ptr<FileParser> parser = parserFactory.CreateFileParse(filePath);
            if (!parser) {
                continue;
            }
            // 从上次解析的偏移量开始解析新的数据
            parser->ParseData(filePath, offset);
            // 获取到最新数据交给infomanager追加到老数据里并做更新
            viewManager.AppendNewFileInfo(filePath, offset, parser->GetTags(), parser->GetTagToHistoGraph());
            //  获取合并之后的新数据
            std::map<std::string, HistogramGraph> newData = viewManager.GetHistoInfoByFilePath(filePath);
            filePathToInfo[filePath] = FilterHistoDataByTag(pathToTags.second, viewManager.GetHistoInfoByFilePath(filePath));
            // 处理是否有新增的tag
            filePathToNewTags[filePath] = viewManager.GetNewTagsByFilePath(filePath);
        };
        GetHistoDataResponse rsp(filePathToInfo, filePathToNewTags);
        resultStr = rsp.ToJsonString();
        return true;
    }

    // 根据前端请求返回需要的tag数据
    std::map<std::string, HistogramGraph> GetHistoDataRequestHandler::FilterHistoDataByTag(const std::set<std::string> &tags,
                                                                                           const std::map<std::string, HistogramGraph> &histoGraphs)
    {
        std::map<std::string, HistogramGraph> result;
        for (const auto & tag : tags) {
            if (histoGraphs.find(tag) != histoGraphs.end()) {
                result[tag] = histoGraphs[tag];
            }
        }
        return result;
    }
} // Histogram
