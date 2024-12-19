/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef CONCEPTDEFS_H
#define CONCEPTDEFS_H
#include <numeric>
#include <random>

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
#include "proto/mindspore_summary.pb.h"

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

        HistogramLine(int64_t step, mindspore::irpb::Summary_Histogram histogram) {
            step_ = step;
            for (auto& bucket : histogram.buckets()) {
                bucketLimit_.push_back(bucket.left() + bucket.width());
                bucket_.push_back(bucket.count());
            }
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
        // 记录上一次getdata请求的时候hsitogramLines_长度，初始未请求时是0
        uint64_t length{0};
        // 下采样的缓存数据
        std::vector<HistogramLine> downsampleCatchLines;
        HistogramGraph() = default;
        explicit  HistogramGraph(const std::vector<HistogramLine>& hsitogramLines) : hsitogramLines_(hsitogramLines) {}
        void AddValue(const HistogramLine& line) {
            hsitogramLines_.push_back(line);
        }
        void MergeData(const HistogramGraph& graph) {
            hsitogramLines_.insert(hsitogramLines_.begin(),graph.hsitogramLines_.begin(), graph.hsitogramLines_.end());
        }

        // 对数据进行下采样
        void SetdDownsampleCatchLines() {
            constexpr int reservoirNum = 50;
            // hsitogramLines_ 小于 length 或者抽样数量比存储的数量多
            if (hsitogramLines_.size() <= length || reservoirNum > hsitogramLines_.size()) {
                return;
            }

            std::vector<int> indices(hsitogramLines_.size() - 1);
            std::iota(indices.begin(), indices.end(), 0);

            // 使用固定的随机数种子0进行随机打乱
            std::default_random_engine generator(0);
            std::shuffle(indices.begin(), indices.end(), generator);

            // 选择前k - 1 个元素，并添加最后一个元素
            indices.resize(reservoirNum - 1);
            std::sort(indices.begin(), indices.end());
            indices.push_back(hsitogramLines_.size() - 1);

            std::vector<HistogramLine> result;
            for (int idx : indices) {
                downsampleCatchLines.push_back(hsitogramLines_[idx]);
            }
        }

        void UpdateCatchData() {
            // 更新缓存的下采样数据
            SetdDownsampleCatchLines();
            // 更新长度到最新的长度
            length = hsitogramLines_.size();
        }

        value_t CreatHistogramValue(document_t::AllocatorType& allocator) {
            // 获取json说明接收到了getdata的请求,所以更新下采样数据
            UpdateCatchData();
            // 转成json格式
            value_t hsitogramLinesValue(rapidjson::kArrayType);
            for (auto& hsitogramLine: downsampleCatchLines) {
                value_t histogram = hsitogramLine.CreatHistoLineValue(allocator);
                hsitogramLinesValue.PushBack(histogram, allocator);
            }
            return hsitogramLinesValue;
        }
    };
}
#endif //CONCEPTDEFS_H
