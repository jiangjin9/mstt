/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#ifndef REQUEST_DEF_H
#define REQUEST_DEF_H

#include <string>
#include <vector>
#include "rapidjson.h"
#include "document.h"

#include "HistoConceptDefs.h"

namespace Insight::Histogram {
    using document_t = rapidjson::Document;
    using value_t = rapidjson::Value;
    using size_type_t =rapidjson::SizeType;
    struct ImportRequest {
        std::vector<std::string> rootPathList;
        ImportRequest() = default;
        explicit ImportRequest(std::string_view request) {
            std::string jsonString(request);
            document_t document;
            if (document.Parse(jsonString.c_str()).HasParseError()) {
                return;
            }
            if (document.HasMember("rootPaths") && document["rootPaths"].IsArray()) {
                const value_t& pathList = document["rootPaths"];
                for (size_type_t i = 0; i < pathList.Size(); i++) {
                    if (pathList[i].IsString()) {
                        rootPathList.emplace_back(pathList[i].GetString());
                    }
                }
            }
        }
    };

   //  获取新增文件的接口，返回rootpath下面路径列表，没有入参 filrlist
    struct GetNewFilePathRequest {
    };

    // 更新file和tag的映射关系, 返回的是file tagsd对应关系，这部分一定是没有解析过的文件最新导入进来
    struct AddImportFileRequest {
        std::vector<std::string> filepathList;  //确定的具体文件
        AddImportFileRequest() = default;
        explicit AddImportFileRequest(std::string_view request) {
            std::string jsonString(request);
            document_t document;
            if (document.Parse(jsonString.c_str()).HasParseError()) {
                return;
            }
            if (document.HasMember("filePathList") && document["filePathList"].IsArray()) {
                const value_t& pathList = document["filePathList"];
                for (size_type_t i = 0; i < pathList.Size(); i++) {
                    if (pathList[i].IsString()) {
                        filepathList.emplace_back(pathList[i].GetString());
                    }
                }
            }
        }
    };

    /*
     * 前端发送的json请求格式如下
     * {
     *    "filePathTotags": [
     *        {"filepath": "/home/text/path1", "tag": "tagXXX1"},
     *        {"filepath": "/home/text/path2", "tag": "tagXXX2"},
     *    ]
     * }
     **/
    // 获取具体某个图的时候，会限定是哪个文件的哪个tag的图。一个文件可能有多个
    struct GetHistoDataRequest {
        std::map<std::string, std::set<std::string>> filePathTotags;
        GetHistoDataRequest() = default;
        explicit GetHistoDataRequest(std::string_view request)
        {
            std::string jsonString(request);
            document_t document;
            if (document.Parse(jsonString.c_str()).HasParseError()) {
                return;
            }
            if (document.HasMember("filePathToTags") && document["filePathToTags"].IsArray()) {
                const value_t& pathList = document["filePathToTags"];
                for (size_type_t i = 0; i < pathList.Size(); i++) {
                    const value_t& pathToTag = pathList[i];
                    if (!pathToTag.HasMember("filePath") || !pathToTag.HasMember("tag")) {
                        continue;
                    }
                    if (!pathToTag["filePath"].IsString() || !pathToTag["tag"].IsString()) {
                        continue;
                    }
                    std::string path = pathToTag["filePath"].GetString();
                    if (filePathTotags.find(path) == filePathTotags.end()) {
                        filePathTotags[path] = std::set<std::string>();
                    }
                    filePathTotags[path].insert(pathToTag["tag"].GetString());
                }
            }
        }
    };
}
#endif //REQUEST_DEF_H
