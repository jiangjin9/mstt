/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */

#ifndef WEBSOCKETEXAMPLEMODULE_H
#define WEBSOCKETEXAMPLEMODULE_H
#include "BaseModule.h"

namespace Insight::Example {
class WebSocketExampleModule : public Dic::Module::BaseModule
{
public:
    WebSocketExampleModule();
    ~WebSocketExampleModule() override;
    void RegisterRequestHandlers() override;
    void OnRequest(std::unique_ptr<Dic::Protocol::Request> request) override;
};
}
#endif //WEBSOCKETEXAMPLEMODULE_H
