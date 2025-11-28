/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef TESTUITL_H
#define TESTUITL_H
#include <random>
#include <memory>
#include <vector>
#include "defs/ConceptDefs.h"
#include "FileManager/File.h"
using namespace Insight::Scalar;
using namespace Insight::Scalar::FileInfo;

namespace Insight::UnitTest {
inline std::vector<ScalarPoint> GenerateRandomData(std::tuple<int64_t, int64_t> stepRange,
                                            std::tuple<float, float> valueRange)
{
    auto [start, end] = stepRange;
    auto [min, max] = valueRange;
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<int64_t> dist(min, max);

    std::vector<ScalarPoint> res;
    res.reserve(end - start + 1);
    for (uint64_t i = 0; i + start <= end; i++) {
        res.emplace_back(start + i, dist(gen));
    }
    return res;
}

inline std::shared_ptr<File> GetFileInfo(std::string filePath)
{
    return std::make_shared<File>(filePath, ParseDataType::TF_EVENT);
}

inline std::shared_ptr<File> GetFileInfoWithData(std::string filePath, std::string_view tag,
                                          std::tuple<int64_t, int64_t> stepRange = {0, 100},
                                          std::tuple<float, float> valueRange = {0, 1.0})
{
    auto file = GetFileInfo(filePath);
    file->UpdateData(tag, GenerateRandomData(stepRange, valueRange));
    return file;
}

inline std::vector<ScalarPoint> GetFileData(std::shared_ptr<File> file, std::string_view tag, uint64_t start = 0,
                                     uint64_t end = std::numeric_limits<uint64_t>::max(),
                                     DataMode mode = DataMode::NORMAL)
{
    auto dataView = file->GetData(tag, start, end, mode);
    return dataView[0].GetElements();
}

inline std::vector<LineData> GetFileDataView(std::shared_ptr<File> file, std::string_view tag, uint64_t start = 0,
                                     uint64_t end = std::numeric_limits<uint64_t>::max(),
                                     DataMode mode = DataMode::NORMAL)
{
    auto dataView = file->GetData(tag, start, end, mode);
    return dataView;
}


inline bool ScalarPointsCheck(const std::vector<ScalarPoint>& points, std::tuple<uint64_t, uint64_t> stepRange, std::tuple<float, float> valueRange)
{
    if (points.empty()) {
        return false;
    }
    auto [start, end] = stepRange;
    auto [min, max] = valueRange;
    if (points[0].step_ != start || points[points.size() - 1].step_ != end) {
        return false;
    }
    return std::all_of(points.begin(), points.end(), [min, max](const auto& point) {
        return point.value_ >= min && point.value_ <= max;
    });
}
}
#endif //TESTUITL_H
