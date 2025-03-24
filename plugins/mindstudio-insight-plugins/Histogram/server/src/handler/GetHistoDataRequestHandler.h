/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#ifndef GET_HISTO_DATA_REQUEST_HANDLER_H
#define GET_HISTO_DATA_REQUEST_HANDLER_H

#include <string>
#include <map>
#include <vector>
#include <set>
#include "iostream"
#include "ApiHandler.h"
#include "defs/RequestDef.h"

namespace Insight::Histogram::handler {

    class GetHistoDataRequestHandler : public Dic::Core::PostHandler{
    public:
        bool run(std::string_view data, std::string &result) override;
    private:
        bool HandleRequest(std::string_view data, std::string &resultStr);
        std::map<std::string, HistogramGraph> FilterHistoDataByTag(std::set<std::string> tags,
                                                                   const std::map<std::string, HistogramGraph> &histoGraphs);
    };

} // Histogram

#endif //GET_HISTO_DATA_REQUEST_HANDLER_H
