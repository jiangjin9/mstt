/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_TOKENLINE_H
#define MINDSTUDIO_SCALAR_TOKENLINE_H

#include <functional>
#include "GraphLine/LineOp/LineOp.h"
#include "ScalarVisuallyServer.h"

namespace Insight::Scalar {
class TokenLineOp : public LineOp
{
public:
    TokenLineOp()
    {
        mode_ = DataMode::TOKEN;
        view_ = false;
    }

    ~TokenLineOp() override = default;

    void Process(std::vector<LineData>& line) override
    {
        for (auto& lineData : line) {
            lineData.GatherElement();
            auto fileInfo = ScalarVisuallyServer::Instance().GetFileInfo(lineData.file());
            if (fileInfo == nullptr) {
                continue;
            }
            double tokenCof = fileInfo->GetTokenCof();
            if (tokenCof < 1.0) {
                tokenCof = 1.0;
            }
            std::for_each(lineData.lower(), lineData.upper(), [this, tokenCof](ScalarPoint& point) {
                point.step_ = static_cast<int64_t>(tokenCof * static_cast<double>(point.step_));
            });
        }
    }

    std::shared_ptr<LineOp> Clone() override
    {
        auto res = std::make_shared<TokenLineOp>();
        res->SetBasicInfo(this->tag_, this->file_, this->left_, this->right_);
        return res;
    }
};
}
#endif //MINDSTUDIO_SCALAR_TOKENLINE_H
