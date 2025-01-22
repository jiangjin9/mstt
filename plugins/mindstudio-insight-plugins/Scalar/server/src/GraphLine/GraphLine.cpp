/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#include "GraphLine.h"
#include <algorithm>
#include "LineOp/SmoothingLineOp.h"
#include "LineOp/NormalLineOp.h"
#include "LineOp/TokenLineOp.h"

using namespace Insight::Scalar::Protocol;

void GraphLine::OpProcess()
{
    std::sort(lineOps_.begin(), lineOps_.end(), [](auto &l, auto &r) {
        return l->GetType() < r->GetType();
    });
    std::for_each(lineOps_.begin(), lineOps_.end(), [this](std::shared_ptr<LineOp> &ops) {
        ops->SetData(this->srcData_.begin(), this->srcData_.end());
        ops->ProcessData();
        ops->UpdateToSrc(srcData_);
    });
}

std::vector<Insight::Scalar::ScalarPoint> GraphLine::GetLineData()
{
    return std::move(srcData_);
}

void GraphLine::BuildFromJson(std::tuple<std::string, std::string, uint64_t, bool, bool> basicInfo, const json_t &param,
                              const std::unordered_map<LineType, std::shared_ptr<LineOp>> &lineOpsMap,
                              std::vector<GraphLine> &lines)
{
    std::string tag = std::get<0>(basicInfo);
    std::string file = std::get<1>(basicInfo);
    uint64_t offset = std::get<2>(basicInfo);
    bool tokenMode = std::get<3>(basicInfo);
    bool smoothingMode = std::get<4>(basicInfo);
    auto type = CastLineType(param["type"].GetString());
    switch (type) {
        case LineType::SMOOTHING: {
            // normal + smoothing
            GraphLine normalSmoothing(tag, file, offset);
            normalSmoothing.type_ = LineType::NORMAL_SMOOTHING;
            if (!tokenMode && smoothingMode) {
                normalSmoothing.lineOps_.emplace_back(lineOpsMap.at(LineType::SMOOTHING)->Clone());
            }
            lines.emplace_back(std::move(normalSmoothing));
            // token + smoothing
            GraphLine tokenSmoothing(tag, file, offset);
            tokenSmoothing.type_ = LineType::TOKEN_SMOOTHING;
            if (tokenMode && smoothingMode) {
                tokenSmoothing.lineOps_.emplace_back(lineOpsMap.at(LineType::SMOOTHING)->Clone());
                tokenSmoothing.lineOps_.emplace_back(lineOpsMap.at(LineType::TOKEN)->Clone());
            }
            lines.emplace_back(std::move(tokenSmoothing));
            break;
        }
        case NORMAL: {
            GraphLine normal(tag, file, offset);
            normal.type_ = LineType::NORMAL;
            if (!tokenMode) {
                normal.lineOps_.emplace_back(lineOpsMap.at(LineType::NORMAL)->Clone());
            }
            lines.emplace_back(std::move(normal));
            break;
        }
        case TOKEN: {
            GraphLine token(tag, file, offset);
            token.type_ = LineType::TOKEN;
            if (tokenMode) {
                token.lineOps_.emplace_back((lineOpsMap.at(LineType::NORMAL)->Clone()));
                token.lineOps_.emplace_back(lineOpsMap.at(LineType::TOKEN)->Clone());
            }
            lines.emplace_back(std::move(token));
            break;
        }
        case UNKNOWN:
        case SAMPLE:
            break;
    }
}

void GraphLine::BuildLineOps(const json_t &param, const std::string &tag, const std::string &file, uint64_t offset,
                             std::unordered_map<LineType, std::shared_ptr<LineOp>> &opsMap)
{
    auto type = CastLineType(param["type"].GetString());
    std::shared_ptr<LineOp> ops;
    switch (type) {
        case LineType::SMOOTHING: {
            ops = std::make_unique<SmoothingLineOp>();
            ops->SetBasicInfo(tag, file, offset);
            ops->BuildFromJson(param);
            break;
        }
        case NORMAL: {
            ops = std::make_unique<NormalLineOp>();
            ops->SetBasicInfo(tag, file, offset);
            ops->BuildFromJson(param);
            break;
        }
        case TOKEN: {
            ops = std::make_unique<TokenLineOp>();
            ops->SetBasicInfo(tag, file, offset);
            ops->BuildFromJson(param);
            break;
        }
        case UNKNOWN:
        case SAMPLE:
            break;
    }
    if (ops != nullptr) {
        opsMap.insert({type, ops});
    }
}
