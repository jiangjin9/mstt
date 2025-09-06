/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/

#include "AddImportFileRequestHandler.h"
#include "histoParser/FileParser.h"
#include "defs/ResponseDef.h"
#include "utils/FileUtils.h"
#include "defs/RequestDef.h"

namespace Insight::Histogram::handler {
using namespace Insight::Histogram::Parser;
    bool AddImportFileRequestHandler::HandleRequest(std::string_view data, std::string &resultStr)
    {
        AddImportFileRequest req(data);
        // 解析并获取文件和tag映射数据
        ImportResponse rsp(GetTagsByFilePath(req.filepathList));
        resultStr = rsp.ToJsonString();
        return true;
    }
} // Histogram
