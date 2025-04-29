/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/

#ifndef UPDATEIMPORTFILEREQUESTHANDLER_H
#define UPDATEIMPORTFILEREQUESTHANDLER_H

#include <string>
#include "ImportRequestHandler.h"

namespace Insight::Histogram::handler {
    class AddImportFileRequestHandler : public ImportRequestHandler {
        bool HandleRequest(std::string_view data, std::string &resultStr) override;
    };
} // Histogram
#endif //UPDATEIMPORTFILEREQUESTHANDLER_H
