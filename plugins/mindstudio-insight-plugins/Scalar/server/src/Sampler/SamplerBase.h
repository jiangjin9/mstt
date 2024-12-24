/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#ifndef MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_SAMPLERBASE_H_
#define MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_SAMPLERBASE_H_

#include <memory>
#include <vector>
#include "defs/ConceptDefs.h"

using namespace Insight::Scalar;
namespace Insight::Scalar::Sample {
struct SampleParam {
    SampleParam() = default;

    SampleParam(std::string algorithm, float weight) : algorithm_(std::move(algorithm)), weight(weight)
    {}

    std::string algorithm_;
    float weight{0};
};

/**
 * @brief use for data sampler
 */
class SamplerBase {
public:
    SamplerBase() = default;

    virtual std::string GetAlgorithm()
    { return algorithm_; }

    virtual ~SamplerBase() = default;

    virtual void SetSampleParam(std::unique_ptr<SampleParam> param) = 0;

    virtual std::vector<ScalarPoint> Sample(const std::vector<ScalarPoint> &original, uint32_t start, int32_t end) = 0;

    virtual bool IsSameParam(SampleParam *param) = 0;

protected:
    std::string algorithm_;
};
}
#endif //MINDSTUDIO_BOARD_PLUGINS_MINDSTUDIO_INSIGHT_PLUGINS_SCALAR_SERVER_SRC_SAMPLER_SAMPLERBASE_H_
