/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef MINDSTUDIO_BOARD_SAMPLERFACTORY_H
#define MINDSTUDIO_BOARD_SAMPLERFACTORY_H

#include "SamplerBase.h"
#include "IRLowPassSampler.h"
#include <memory>
#include <functional>
#include <unordered_map>
#include <string_view>
#include <string>

namespace Insight::Scalar::Sample {
class SampleFactory {
public:
    static SampleFactory &Instance()
    {
        static SampleFactory instance;
        return instance;
    }

    SampleFactory()
    {
        sampleMap_.emplace("smoothing", []() {
            return std::make_unique<IRLowPassSampler>();
        });
    }

    std::unique_ptr<SamplerBase> GetSampler(std::string_view algorithm)
    {
        auto it = sampleMap_.find(algorithm);
        if (it == sampleMap_.end()) {
            return nullptr;
        }
        auto func = it->second;
        return func();
    }

private:
    std::unordered_map<std::string_view, std::function<std::unique_ptr<SamplerBase>()>> sampleMap_{};
};

}
#endif //MINDSTUDIO_BOARD_SAMPLERFACTORY_H
