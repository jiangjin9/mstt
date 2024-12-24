/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#ifndef MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_IRLOWPASSSAMPLER_H_
#define MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_IRLOWPASSSAMPLER_H_

#include "SamplerBase.h"
#include <unordered_map>

using namespace Insight::Scalar::Sample;

class IRLowPassSampler : public SamplerBase {
public:
    IRLowPassSampler()
    {
        algorithm_ = "smoothing";
    };

    void SetSampleParam(std::unique_ptr<SampleParam> param) override;

    std::vector<ScalarPoint> Sample(const std::vector<ScalarPoint> &original, uint32_t start, int32_t length) override;

    bool IsSameParam(SampleParam *param) override;

private:
    float weight_{0.0};
    float last_{0.0};
    uint32_t numAccum_{0};
};

#endif //MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_IRLOWPASSSAMPLER_H_
