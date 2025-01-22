/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_SMOOTHINGLINEOP_H
#define MINDSTUDIO_SCALAR_SMOOTHINGLINEOP_H

#include "GraphLine/LineOp/LineOp.h"
#include "Smoother/SmootherFactory.h"
#include "ScalarVisuallyServer.h"

using namespace Insight::Scalar::Smoothing;
namespace Insight::Scalar {
class SmoothingLineOp : public LineOp {
public:
    SmoothingLineOp()
    {
        type_ = LineType::SMOOTHING;
    }

    ~SmoothingLineOp() override = default;

    void BuildFromJson(const Insight::Scalar::json_t &param) override
    {
        algorithm_ = param["algorithm"].GetString();
        weight_ = param["weight"].GetDouble();
        offset_ = param["offset"].GetUint64();
    }

    void ProcessData() override
    {
        // do nothing
        ScalarVisuallyServer::Instance().UpdateSmoothingParam(tag_, file_,
                                                              std::make_unique<SmoothingParam>(algorithm_, weight_));
        data_ = ScalarVisuallyServer::Instance().GetGraphSmoothingData(tag_, file_, offset_);
    }

    void UpdateToSrc(std::vector<ScalarPoint> &data) override
    {
        data = std::move(data_);
    }

    std::shared_ptr<LineOp> Clone() override
    {
        auto res = std::make_shared<SmoothingLineOp>();
        res->file_ = this->file_;
        res->offset_ = this->offset_;
        res->tag_ = this->tag_;
        res->algorithm_ = this->algorithm_;
        res->weight_ = this->weight_;
        return res;
    }

    bool Valid() override
    {
        return !file_.empty() && !algorithm_.empty();
    }

public:
    std::string algorithm_;
    double weight_;
};
}
#endif //MINDSTUDIO_BOARD_SMOOTHINGLINEOP_H
