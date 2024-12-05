/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef CONCEPTDEFS_H
#define CONCEPTDEFS_H
#include "rapidjson.h"
#include "document.h"
#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else
#include <experimental/filesystem>
namespace fs = std::experimental::filesystem;
#endif
#include <cstdint>

namespace Insight::Scalar {
using json_t = rapidjson::Value;
using document_t = rapidjson::Document;
enum class ParseDataType {
    MINDSPORE_SUMMARY = 0,
    TF_EVENT = 1,
    TEXT_LOG = 2,
    Unknown = 3
};

enum ErrCode : int {
    OK = 0,
    INVALID_REQUEST_JSON,
    REQUEST_INVALID_PARAM,
    INVALID_PATH
};
struct ScalarPoint {
    ScalarPoint() = default;
    ScalarPoint(const int64_t step, const float value) : step_(step), value_(value)
    {};
    int64_t step_{0};
    float value_{0};
};
}
#endif //CONCEPTDEFS_H
