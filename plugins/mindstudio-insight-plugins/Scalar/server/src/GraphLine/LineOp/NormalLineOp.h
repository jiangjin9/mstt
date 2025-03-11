/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_NORMALLINE_H
#define MINDSTUDIO_SCALAR_NORMALLINE_H

#include "GraphLine/LineOp/LineOp.h"

namespace Insight::Scalar {

class NormalLineOp : public LineOp {
public:
    NormalLineOp()
    {
        type_ = LineType::NORMAL;
    }

    ~NormalLineOp() override = default;

    void ProcessData() override
    {
        data_ = ScalarVisuallyServer::Instance().GetGraphData(tag_, file_, offset_);
    }

    void BuildFromJson([[maybe_unused]] const json_t &lineParam) override
    {
        // do nothing
    }

    void UpdateToSrc(std::vector<ScalarPoint> &data) override
    {
        data = std::move(data_);
    }

    std::shared_ptr<LineOp> Clone() override
    {
        auto res = std::make_shared<NormalLineOp>();
        res->tag_ = this->tag_;
        res->file_ = this->file_;
        res->offset_ = this->offset_;
        return res;
    }
};
}
#endif //MINDSTUDIO_BOARD_NORMALLINE_H
