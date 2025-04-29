/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef IMPORT_FILE_REQUEST_HANDLER_H
#define IMPORT_FILE_REQUEST_HANDLER_H

#include <string>
#include "ImportRequestHandler.h"

namespace Insight::Histogram::handler {

class ImportProjectRequestHandler : public ImportRequestHandler {
    bool HandleRequest(std::string_view data, std::string &resultStr) override;
};

} // Histogram
#endif //IMPORT_FILE_REQUEST_HANDLER_H