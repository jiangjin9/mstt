/*
 * Copyright (c) , Huawei Technologies Co., Ltd. 2025-2025 .All rights reserved.
 */
#ifndef MINDSTUDIO_SCALAR_LINEOP_H
#define MINDSTUDIO_SCALAR_LINEOP_H

#include <string>
#include <memory>
#include <unordered_map>
#include <queue>
#include "Util/ScalaryProtocolUtil.h"

namespace Insight::Scalar {
/**
 * @brief line type
 * @attention use priority queue to manager the sequence of line
 */
enum LineType : int {
    NORMAL = 1, SAMPLE = 0, SMOOTHING = 2, TOKEN = 3, NORMAL_SMOOTHING = 4, TOKEN_SMOOTHING = 5, UNKNOWN = -1
};

inline LineType CastLineType(std::string_view type)
{
    static std::unordered_map<std::string_view, LineType> map = {{"normal",    LineType::NORMAL},
                                                                 {"sample",    LineType::SAMPLE},
                                                                 {"smoothing", LineType::SMOOTHING},
                                                                 {"token",     LineType::TOKEN}};
    if (map.find(type) == map.end()) {
        return LineType::UNKNOWN;
    }
    return map[type];
}

inline std::string_view CastLineTypeStr(LineType type)
{
    static std::unordered_map<LineType, std::string_view> map = {{LineType::NORMAL,           "normal"},
                                                                 {LineType::SAMPLE,           "sample"},
                                                                 {LineType::SMOOTHING,        "smoothing"},
                                                                 {LineType::TOKEN,            "token"},
                                                                 {LineType::NORMAL_SMOOTHING, "normalSmoothing"},
                                                                 {LineType::TOKEN_SMOOTHING,  "tokenSmoothing"}};
    if (map.find(type) == map.end()) {
        return "unknown";
    }
    return map[type];
}

struct LineData {
    std::string_view lineType_;
    std::vector<ScalarPoint> data_;
};

class LineOp {
public:
    virtual ~LineOp() = default;

    using DataIter = std::vector<ScalarPoint>::iterator;

    virtual void BuildFromJson(const json_t &param) = 0;

    inline void SetBasicInfo(const std::string &tag, const std::string &file, uint64_t offset)
    {
        file_ = file;
        tag_ = tag;
        offset_ = offset;
    }

    virtual void SetData(DataIter begin, DataIter end)
    {
        begin_ = begin;
        end_ = end;
    }

    virtual void ProcessData() = 0;

    virtual void UpdateToSrc(std::vector<ScalarPoint> &data) = 0;

    inline enum LineType GetType()
    { return type_; }

    virtual std::shared_ptr<LineOp> Clone() = 0;

    virtual bool Valid()
    { return true; }

public:
    std::string file_;
    std::string tag_;
    uint64_t offset_;
protected:
    LineType type_{LineType::NORMAL};
    DataIter begin_;
    DataIter end_;
    std::vector<ScalarPoint> data_;
};
}
#endif //MINDSTUDIO_BOARD_LINEOP_H
