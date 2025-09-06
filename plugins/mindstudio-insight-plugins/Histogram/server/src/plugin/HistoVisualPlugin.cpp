/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/

#include "document.h"
#include "HistoVisualPlugin.h"

#include "AddImportFileRequestHandler.h"
#include "GetHistoDataRequestHandler.h"
#include "GetNewFilesRequestHandler.h"
#include "PluginsManager.h"
#include "handler/ImportProjectRequestHandler.h"
#include "utils/HistogramProtocolUtil.h"

using namespace Insight;
namespace Insight::Histogram {

    using namespace Insight::Histogram::Protocol;
    using json_t = rapidjson::Value;
    using document_t = rapidjson::Document;

    HistoVisualPlugin::HistoVisualPlugin() : Dic::Core::BasePlugin("HistoVisually") {
        handlers_.emplace("ImportProject", std::make_shared<handler::ImportProjectRequestHandler>());
        handlers_.emplace("GetNewFiles", std::make_shared<handler::GetNewFilesRequestHandler>());
        handlers_.emplace("GetHistoData", std::make_shared<handler::GetHistoDataRequestHandler>());
        handlers_.emplace("AddImportFile", std::make_shared<handler::AddImportFileRequestHandler>());
    }

    std::map<std::string, std::shared_ptr<ApiHandler>> HistoVisualPlugin::GetAllHandlers() {
        std::map<std::string, std::shared_ptr<ApiHandler>> res(handlers_.begin(), handlers_.end());
        return res;
    }

    std::vector<std::string> HistoVisualPlugin::GetModuleConfig() {
        std::vector<std::string> res;
        document_t moduleConfig;
        moduleConfig.SetObject();
        auto &allocator = moduleConfig.GetAllocator();
        AddJsonMember(moduleConfig, "name", "Histogram", allocator);
        AddJsonMember(moduleConfig, "requestName", "Histogram", allocator);
        json_t attributes(rapidjson::kObjectType);
        AddJsonMember(attributes, "src", "./plugins/Histogram/index.html", allocator);
        AddJsonMember(moduleConfig, "attributes", attributes, allocator);
        AddJsonMember(moduleConfig, "isDefault", true, allocator);
        AddJsonMember(moduleConfig, "isCluster", true, allocator);
        AddJsonMember(moduleConfig, "isCompute", true, allocator);
        AddJsonMember(moduleConfig, "isJupyter", true, allocator);
        res.push_back(DumpJsonToStr(moduleConfig));
        return res;
    }
}

Dic::Core::PluginRegister pluginRegister(std::move(std::make_unique<Insight::Histogram::HistoVisualPlugin>()));
