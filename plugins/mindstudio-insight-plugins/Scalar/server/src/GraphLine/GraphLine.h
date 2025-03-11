/*
* Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_GRAPHLINE_H
#define MINDSTUDIO_SCALAR_GRAPHLINE_H

#include <string>
#include <memory>
#include <unordered_map>
#include <queue>
#include <Util/ScalaryProtocolUtil.h>
#include "GraphLine/LineOp/LineOp.h"

namespace Insight::Scalar {
/**
 * @brief abstract factory
 */
class GraphLine {
public:
    GraphLine() = default;

    GraphLine(std::string tag, std::string file, uint64_t offset) : tag_(std::move(tag)), file_(std::move(file)),
                                                                    offset_(offset)
    {};

    inline LineType GetType() const
    { return type_; }

    inline uint64_t GetOffset() const
    { return offset_; }

    static void BuildFromJson(std::tuple<std::string, std::string, uint64_t, bool, bool> basicInfo, const json_t &param,
                              const std::unordered_map<LineType, std::shared_ptr<LineOp>> &lineOpsMap,
                              std::vector<GraphLine> &lines);

    void OpProcess();

    std::vector<ScalarPoint> GetLineData();

    static void BuildLineOps(const json_t &param, const std::string &tag, const std::string &file, uint64_t offset,
                             std::unordered_map<LineType, std::shared_ptr<LineOp>> &opsMap);

private:
    LineType type_{LineType::UNKNOWN};
    std::string tag_;
    std::string file_;
    uint64_t offset_;
    std::vector<std::shared_ptr<LineOp>> lineOps_;
    std::vector<ScalarPoint> srcData_;
};


}
#endif //MINDSTUDIO_SCALAR_GRAPHLINE_H
