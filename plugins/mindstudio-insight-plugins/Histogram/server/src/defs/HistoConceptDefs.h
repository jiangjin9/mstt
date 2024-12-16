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

#include "proto/event.pb.h"

namespace Insight::Histogram {
    using value_t = rapidjson::Value;
    using document_t = rapidjson::Document;

    enum class ParseDataType {
        MindSpore_Summary = 0,
        TF_EVENT = 1,
        Unknown = 2
    };

    enum ErrCode : int {
        OK = 0,
        INVALID_REQUEST_JSON,
        REQUEST_INVALID_PARAM,
        INVALID_PATH
    };

    // 直方图上每一条线，y轴的高度和属于哪一个step，由HistogramProto转化而来
    struct HistogramLine {
        int64_t step_{0};
        std::vector<double> bucket_;
        std::vector<double> bucketLimit_;
        HistogramLine() = default;
        HistogramLine(int64_t step, tensorboard::HistogramProto hisProto) {
            step_ = step;
            std::copy(hisProto.bucket().begin(), hisProto.bucket().end(), std::back_inserter(bucket_));
            std::copy(hisProto.bucket_limit().begin(), hisProto.bucket_limit().end(),
                    std::back_inserter(bucketLimit_));
        }
        value_t CreatHistoLineValue(document_t::AllocatorType& allocator) {
            value_t histoGramLine(rapidjson::kObjectType);
            // bucket_ 数据
            value_t bucket(rapidjson::kArrayType);
            for (const auto& count: bucket_) {
                bucket.PushBack(count, allocator);
            }
            value_t bucketLimit(rapidjson::kArrayType);
            for (const auto& limit: bucketLimit_) {
                bucketLimit.PushBack(limit, allocator);
            }
            histoGramLine.AddMember("step", step_, allocator);
            histoGramLine.AddMember("bucket", bucket, allocator);
            histoGramLine.AddMember("bucketLimit", bucketLimit, allocator);
            return histoGramLine;
        }
    };

    struct HistogramGraph {
        std::vector<HistogramLine> hsitogramLines_;
        HistogramGraph() = default;
        explicit  HistogramGraph(const std::vector<HistogramLine>& hsitogramLines) : hsitogramLines_(hsitogramLines) {}
        void AddValue(const HistogramLine& line) {
            hsitogramLines_.push_back(line);
        }
        void MergeData(const HistogramGraph& graph) {
            hsitogramLines_.insert(hsitogramLines_.begin(),graph.hsitogramLines_.begin(), graph.hsitogramLines_.end());
        }
        value_t CreatHistogramValue(document_t::AllocatorType& allocator) {
            value_t hsitogramLinesValue(rapidjson::kArrayType);
            for (auto& hsitogramLine: hsitogramLines_) {
                value_t histogram = hsitogramLine.CreatHistoLineValue(allocator);
                hsitogramLinesValue.PushBack(histogram, allocator);
            }
            return hsitogramLinesValue;
        }
    };
}
#endif //CONCEPTDEFS_H
