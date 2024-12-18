/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#include "IRLowPassSampler.h"
#include <memory>
#include <algorithm>
#include <math.h>

using namespace Insight::Scalar::Sample;

void IRLowPassSampler::SetSampleParam(std::unique_ptr<SampleParam> param) {
    if (param == nullptr) {
        return;
    }
    if (param->weight != weight_) {
        last_ = 0.0;
        numAccum_ = 0;
        weight_ = param->weight;
    }
}

std::vector<ScalarPoint>
IRLowPassSampler::Sample(const std::vector<ScalarPoint> &original, uint32_t start, int32_t length) {
    if (start > original.size() || weight_ == 0.0) {
        return {};
    }
    if (start == 0) // frontend reopen or fresh, need clean cache
    {
        last_ = 0.0;
        numAccum_ = 0;
    }
    size_t dataLen = original.size() - start;
    if (length != -1) // -1
    {
        dataLen = length > dataLen ? dataLen : length;
    }
    std::vector<ScalarPoint> result;
    result.reserve(dataLen);
    float firstValue = original[0].value_;
    bool isConstant = std::all_of(original.begin(), original.end(), [&firstValue](const auto &point) {
        return point.value_ == firstValue;
    });
    for (size_t index = 0; index < dataLen; index++) {
        auto &point = original[index];
        ScalarPoint sampledPoint{};
        sampledPoint.step_ = point.step_;
        if (isConstant || std::isinf(point.value_) || std::isnan(point.value_
        )) {
            sampledPoint.value_ = point.value_;
        } else {
            last_ = last_ * weight_ + (1 - weight_) * point.value_;
            numAccum_++;
            float debiasWeight = 1.0;
            if (weight_ != 1.0) {
                debiasWeight = debiasWeight - static_cast<float>(pow(weight_, numAccum_));
            }
            sampledPoint.value_ = last_ / debiasWeight;
        }
        result.emplace_back(sampledPoint);
    }
    return result;
}

bool IRLowPassSampler::IsSameParam(SampleParam *param) {
    if (param == nullptr) {
        return false;
    }
    if (param->algorithm_ != algorithm_) {
        return false;
    }
    if (param->weight != weight_) {
        return false;
    }
    return true;
}
