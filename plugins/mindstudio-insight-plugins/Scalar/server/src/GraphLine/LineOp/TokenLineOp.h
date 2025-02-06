/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_TOKENLINE_H
#define MINDSTUDIO_SCALAR_TOKENLINE_H

#include "GraphLine/LineOp/LineOp.h"
#include "ScalarVisuallyServer.h"

namespace Insight::Scalar {

class TokenLineOp : public LineOp {
public:
    TokenLineOp()
    {
        type_ = LineType::TOKEN;
    }

    ~TokenLineOp() override = default;

    void BuildFromJson(const Insight::Scalar::json_t &param) override
    {
        auto fileInfo = ScalarVisuallyServer::Instance().GetFileInfo(file_);
        if (fileInfo == nullptr) {
            return;
        }
        double globalBatchSize = param["globalBatchSize"].GetDouble();
        if (globalBatchSize < 0) {
            globalBatchSize = fileInfo->globalBatchSize_;
        }
        double seqLength = param["seqLength"].GetDouble();
        if (seqLength < 0) {
        } else {
            fileInfo->seqLength_ = seqLength;
        }
        if (globalBatchSize < 0 || seqLength < 0) {
            cof_ = -1;
        } else {
            constexpr double THOUSANDTH = 0.001; // 单位转换billion->million
            cof_ = globalBatchSize * seqLength * THOUSANDTH;
        }
    }

    void ProcessData() override
    {
        if (this->cof_ <= 0) {
            return;
        }
        std::for_each(begin_, end_, [this](ScalarPoint &point) {
            point.step_ = point.step_ * cof_;
        });
    }

    void UpdateToSrc([[maybe_unused]] std::vector<ScalarPoint> &data) override
    {
    }

    std::shared_ptr<LineOp> Clone() override
    {
        auto res = std::make_shared<TokenLineOp>();
        res->SetBasicInfo(this->tag_, this->file_, this->offset_);
        res->SetCof(this->cof_);
        return res;
    }

    bool Valid() override
    {
        return !file_.empty() && cof_ > 0;
    }

    double Cof() const { return cof_; }

    void SetCof(double cof) { cof_ = cof; }

private:
    double cof_{-1};
    // token (B) = cof * step, cof = global_batch_size * seqlenth * 0.001, B=billion, 0.001(million->billion)
};
}
#endif //MINDSTUDIO_BOARD_TOKENLINE_H
