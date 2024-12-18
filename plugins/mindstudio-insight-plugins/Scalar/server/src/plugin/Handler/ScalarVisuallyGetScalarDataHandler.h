/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#ifndef BOARD_PLUGINS_SCALARVISUALLY_SRC_PLUGIN_HANDLER_SCALARVISUALLYGETSCALARDATAHANDLER_H_
#define BOARD_PLUGINS_SCALARVISUALLY_SRC_PLUGIN_HANDLER_SCALARVISUALLYGETSCALARDATAHANDLER_H_

#include "ApiHandler.h"
#include "ScalarVisuallyServer.h"
#include "Util/ScalaryProtocolUtil.h"
#include "GraphManager/GraphManager.h"

namespace Insight::Scalar {
using namespace Dic::Core;
using namespace Scalar::Protocol;
using namespace Scalar::GraphOp;

class ScalarVisuallyGetScalarDataHandler : public PostHandler {
public:
    bool run(std::string_view data, std::string &resultStr) override;

    static bool CheckParamValid(const document_t &request);

private:
    static void SetResponse(std::vector<GraphData> &&responseData,
                            std::string &resultStr);

    static inline ErrCode ParseRequestFromJson(std::string_view data,
                                               GetScalarDataRequest &request,
                                               std::string &errMsg);
};
}

#endif //BOARD_PLUGINS_SCALARVISUALLY_SRC_PLUGIN_HANDLER_SCALARVISUALLYGETSCALARDATAHANDLER_H_
