/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#ifndef PARSERFACTORY_H
#define PARSERFACTORY_H

#include <memory>
#include <regex>
#include "defs/HistoConceptDefs.h"
#ifdef _WIN32
#include <filesystem>
namespace filesystem = std::filesystem;
#else
#include <experimental/filesystem>
namespace filesystem = std::experimental::filesystem;
#endif
#include "TFEventParser.h"
#include "MindsporeParser.h"

namespace Insight::Histogram::Parser {
using namespace Insight::Histogram;

class ParserFactory {
public:
    std::shared_ptr<FileParser> CreateFileParse(std::string_view filePath) {
        ParseDataType type = GetFileType(filePath);
        if (parsers_.find(type) == parsers_.end()) {
            return nullptr;
        }
        return parsers_[type];
    }
private:
    inline ParseDataType GetFileType(std::string_view filePath) {
        for (const auto &[k, v]: fileTypeMap_) {
            std::regex regex(k);
            std::smatch match;
            std::string fileName = filesystem::path(filePath).filename().string();
            if (std::regex_search(fileName, match, regex)) {
                return v;
            }
        }
        return ParseDataType::Unknown;
    }

    std::map<ParseDataType, std::shared_ptr<FileParser> > parsers_ = {
            {ParseDataType::TF_EVENT,          std::make_shared<TFEventParser>()},
            {ParseDataType::MindSpore_Summary, std::make_shared<MindsporeParser>()},
            {ParseDataType::Unknown,           nullptr}
    };

    std::map<std::string, ParseDataType> fileTypeMap_ = {
            {R"(out.tfevent)",        ParseDataType::TF_EVENT},
            {R"(out.events.summary)", ParseDataType::MindSpore_Summary}
    };
};
}

#endif //PARSERFACTORY_H
