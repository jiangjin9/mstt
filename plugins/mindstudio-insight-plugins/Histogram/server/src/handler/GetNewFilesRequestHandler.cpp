/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "GetNewFilesRequestHandler.h"
#include "histogramViewManager.h"
#include "defs/ResponseDef.h"

namespace Insight::Histogram::handler {
    bool GetNewFilesRequestHandler::run(std::string_view data, std::string &result) {
        return HandleRequest(data, result);
    }

    bool GetNewFilesRequestHandler::HandleRequest(std::string_view data, std::string &resultStr)
    {
        // 获取通过文件监控得到的新增文件
        GetNewFilesResponse rsp(HistogramViewManager::getInstance().GetNewFiles());
        // 每次请求过后清空新增文件列表，重新记录从本地请求结束到下次请求开始这个时间段的请求
        resultStr = rsp.ToJsonString();
        return true;
    }
}