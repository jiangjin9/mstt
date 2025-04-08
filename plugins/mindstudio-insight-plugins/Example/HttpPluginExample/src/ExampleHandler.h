/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#ifndef EXAMPLEHANDLER_H
#define EXAMPLEHANDLER_H
#include "ApiHandler.h"
using namespace Dic::Core;

namespace Insight::Example {
class ExampleHandler : public PostHandler
{
public:
    bool run(std::string_view data, std::string& result) override
    {
        result = "Received request: " + std::string(data);
        return true;
    }
};
}
#endif //EXAMPLEHANDLER_H
