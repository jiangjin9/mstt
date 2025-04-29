/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#ifndef GET_NEWFILES_REQUEST_HANDLER_H
#define GET_NEWFILES_REQUEST_HANDLER_H

#include <string>
#include <map>
#include <set>
#include "iostream"
#include "ApiHandler.h"

namespace Insight::Histogram::handler {

    class GetNewFilesRequestHandler : public Dic::Core::PostHandler{
    public:
        bool run(std::string_view data, std::string &result) override;
    private:
        bool HandleRequest(std::string_view data, std::string &resultStr);
    };

} // Histogram

#endif //GET_NEWFILES_REQUEST_HANDLER_H
