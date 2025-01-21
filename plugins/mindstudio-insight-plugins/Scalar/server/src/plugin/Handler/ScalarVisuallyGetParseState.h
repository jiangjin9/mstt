/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_HANDLER_GETPARSESTATE_H
#define MINDSTUDIO_SCALAR_HANDLER_GETPARSESTATE_H

#include <tuple>
#include <vector>
#include "ApiHandler.h"
#include "Util/ScalaryProtocolUtil.h"

namespace Insight::Scalar {
using namespace Dic::Core;
using namespace Insight::Scalar::Protocol;

class ScalarVisuallyGetParseState : public PostHandler {
    using ParseState = std::tuple<std::string, bool, uint32_t>;
public:
    ScalarVisuallyGetParseState() = default;

    ~ScalarVisuallyGetParseState() override = default;

    bool run(std::string_view data, std::string &result) override;

    static bool CheckParamValid(const document_t &request);

private:
    static void SetResponse(std::vector<ParseState> &response, std::string &resultStr);

    static inline ErrCode
    ParseRequestFromJson(std::string_view data, std::vector<std::string> &projectNameList, std::string &errMsg);
};
}


#endif //MINDSTUDIO_SCALAR_HANDLER_GETPARSESTATE_H
