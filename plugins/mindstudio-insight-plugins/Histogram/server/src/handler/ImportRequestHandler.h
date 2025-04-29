/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#ifndef IMPORTREQUESTHANDLER_H
#define IMPORTREQUESTHANDLER_H

#include <string>
#include <map>
#include <set>
#include "ApiHandler.h"
#include "histogramViewManager.h"
#include "histoParser/ParserFactory.h"
#include "histoParser/FileParser.h"

namespace Insight::Histogram::handler {
    using namespace Insight::Histogram::Parser;
    class ImportRequestHandler : public Dic::Core::PostHandler{
    public:
        bool run(std::string_view data, std::string &result) override {
            return HandleRequest(data, result);
        }
    protected:
        virtual bool HandleRequest(std::string_view data, std::string &resultStr) = 0;

        std::map<std::string, std::set<std::string>> GetTagsByFilePath(const std::vector<std::string> &fileList)
        {
            std::map<std::string, std::set<std::string>> filepathToTags;
            for (const auto& filepath :fileList) {
                // 逐个解析每个文件的数据
                uint64_t offset = 0;
                ParserFactory parserFactory;
                std::shared_ptr<FileParser> parser = parserFactory.CreateFileParse(filepath);
                if (!parser) {
                    continue;
                }
                parser->ParseData(filepath, offset);
                std::set<std::string> tags = parser->GetTags();
                // 获取文件到tag的对应关系
                filepathToTags[filepath] = tags;
                // 已经解析完的数据存储在viewManager单例里， tag 和 具体图的数据都要存储进去
                HistogramViewManager::getInstance().SetViewFileList(filepath, offset, tags, parser->GetTagToHistoGraph());
            }
            // 把filepathToTags 塞给response转换成json返回给前端
            return filepathToTags;
        }
    };

} // Histogram
#endif //IMPORTREQUESTHANDLER_H
