/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/

#include "ImportProjectRequestHandler.h"
#include "histoParser/ParserFactory.h"
#include "defs/ResponseDef.h"
#include "utils/FileUtils.h"
#include "RequestDef.h"

namespace Insight::Histogram::handler {
    using namespace Insight::Histogram::Parser;

    bool ImportProjectRequestHandler::HandleRequest(std::string_view data, std::string &resultStr)
    {
        // 工程最开始进来的时候先清空所有数据，停掉文件监控
        HistogramViewManager::getInstance().Reset();
        ImportRequest req(data);
        std::vector<std::string> pathList = req.rootPathList;
        if (!fs::is_directory(pathList[0])) {
            ResponseDef response("ERROR: The path is not a directory.", false, 0);
            resultStr = response.ToJsonString();
            return false;
        }
        // 根目录只有一个，每次只查看一个工程下的数据，不支持集群数据
        std::vector<std::string> fileList = util::GetListFilesInDirectory(req.rootPathList[0]);

        // 获取到当前文件夹下的所有文件之后，开启文件监控，记录新增文件
        HistogramViewManager::getInstance().StartFileWatch(req.rootPathList[0]);
        std::map<std::string, std::set<std::string>> fileToTags = GetTagsByFilePath(fileList);
        ImportResponse rsp(fileToTags);
        resultStr = rsp.ToJsonString();
        return true;
    }

} // Histogram
