/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef CONCEPTDEFS_H
#define CONCEPTDEFS_H

#include <strings.h>
#ifdef _WIN32
    #include <filesystem>
    namespace fs = std::filesystem;
#else
#include <experimental/filesystem>
namespace fs = std::experimental::filesystem;
#endif

#include <cstdint>
#include <sstream>
#include <iomanip>      // std::get_time
#include <ctime>        // struct std::tm
#include <algorithm>
#include <mutex>
#include "rapidjson.h"
#include "document.h"

namespace Insight::Scalar {
using json_t = rapidjson::Value;
using document_t = rapidjson::Document;

enum class ParseDataType
{
    MINDSPORE_SUMMARY = 0, TF_EVENT = 1, TEXT_LOG = 2, Unknown = 3
};

enum ErrCode : int
{
    OK = 0, INVALID_REQUEST_JSON, REQUEST_INVALID_PARAM, INVALID_PATH
};

enum class DataMode
{
    NORMAL,
    SMOOTHING,
    TOKEN,
    SAMPLE,
    TOKEN_NORMAL,
    TOKEN_SMOOTHING
};

struct ScalarPoint
{
    ScalarPoint() = default;

    ScalarPoint(const ScalarPoint& other)
    {
        step_ = other.step_;
        value_ = other.value_;
        wallTime_ = other.wallTime_;
        localTime_ = other.localTime_;
    }

    ScalarPoint(const int64_t step, const float value) : step_(step), value_(value)
    {
    };

    ScalarPoint(const int64_t step, const float value, const double wallTime) : ScalarPoint(step, value)
    {
        wallTime_ = wallTime;
        localTime_ = CastWallTimeToLocalTime(wallTime_);
    };

    ScalarPoint(const int64_t step, const float value, const std::string& localTime) : ScalarPoint(step, value)
    {
        localTime_ = localTime;
        wallTime_ = CastLocalTimeToWallTime(localTime_);
    }

    [[nodiscard]] const std::string& GetLocalTime() const
    {
        return localTime_;
    }

    static std::string CastWallTimeToLocalTime(double wallTime)
    {
        if (wallTime == -1) {
            return "";
        }
        static std::mutex m;

        auto seconds = static_cast<time_t>(wallTime);
        int millseconds = static_cast<int>((wallTime - seconds) * 1000); // 将秒转化为毫秒
        std::tm tmInfo{};
        std::unique_lock lock(m);
        localtime_r(&seconds, &tmInfo);
        std::ostringstream oss;
        constexpr int precision = 3;
        oss << std::put_time(&tmInfo, "%Y-%m-%d %H:%M:%S") << "," << std::setfill('0') << std::setw(precision)
            << millseconds;
        return oss.str();
    }

    static double CastLocalTimeToWallTime(const std::string& localTime)
    {
        std::tm tm_info = {};
        std::istringstream ss(localTime);
        // 解析日期和时间部分 (不使用 std::get_time)
        constexpr int widthYear = 4;
        constexpr int widthOthers = 2;
        char dash; // 用于解析分隔符
        ss >> std::setw(widthYear) >> tm_info.tm_year >> dash // 解析年份
            >> std::setw(widthOthers) >> tm_info.tm_mon >> dash // 解析月份
            >> std::setw(widthOthers) >> tm_info.tm_mday >> std::ws // 解析日，跳过空白字符
            >> std::setw(widthOthers) >> tm_info.tm_hour >> dash // 解析小时
            >> std::setw(widthOthers) >> tm_info.tm_min >> dash // 解析分钟
            >> std::setw(widthOthers) >> tm_info.tm_sec; // 解析秒

        // 处理毫秒部分
        size_t dot_pos = localTime.find(',');
        int milliseconds = 0;
        constexpr int precision = 3;
        if (dot_pos != std::string::npos && localTime.length() >= dot_pos + 1 + precision) {
            milliseconds = std::stoi(localTime.substr(dot_pos + 1, precision)); // 获取毫秒部分
        }

        // tm_year 从1900年开始，需要减去1900
        tm_info.tm_year -= 1900;
        // tm_mon 是从0开始的，需要减去1
        tm_info.tm_mon -= 1;

        // 将 tm 结构转换为 time_t
        std::time_t time_seconds = std::mktime(&tm_info);
        if (time_seconds == -1) {
            return 0.0;
        }

        // 将时间戳加上毫秒部分（毫秒转为秒）
        double timestamp = static_cast<double>(time_seconds) + milliseconds / 1000.0;
        return timestamp;
    }

    int64_t step_{0};
    float value_{0};
    double wallTime_{-1};
    std::string localTime_{}; // %Y-%m-%d-%H:%M:%S.%ms
};

using DataIt = std::vector<ScalarPoint>::iterator;

/*
 * 统一数据视图和实际数据的操作
 */
class LineData
{
public:
    LineData(const DataIt lower, const DataIt upper, std::string file): lower_(lower), upper_(upper),
                                                                        file_(std::move(file))
    {
        length_ = std::distance(lower_, upper_) + 1;
    }

    explicit LineData(std::string file): file_(std::move(file)), length_(0)
    {
    }

    /**
     * @brief 按一定步长从迭代器范围中获取元素, 获取后数据由视图转为副本
     * @param step  步长
     */
    void GatherElement(uint64_t step = 1)
    {
        if (!view_ || step == 0) {
            //非视图不支持此操作
            return;
        }
        view_ = false;
        points_.clear();
        if (step == 1) {        // step = 1时用std::transform优化性能
            std::transform(lower_, upper_, std::back_inserter(points_),
                [](const auto& point) {
                    return point;
                });
            lower_ = points_.begin();
            upper_ = points_.end();
            return;
        }
        auto index = lower_;
        auto remain = length_;
        length_ = 0;
        while (remain > 0 && index != upper_) {
            points_.emplace_back(*index);
            if (remain < step) {
                break;
            } else {
                std::advance(index, step);
                remain -= step;
            }
        }
        if (index != upper_) {
            upper_ --;
            points_.push_back(*upper_);
        }
        lower_ = points_.begin();
        upper_ = points_.end();
    }

    std::vector<ScalarPoint> GetElements()
    {
        if (view_) {
            GatherElement(1);
        }
        return std::move(points_);
    }

    [[nodiscard]] std::string file() const
    {
        return file_;
    }

    [[nodiscard]] DataIt lower() const
    {
        return lower_;
    }

    [[nodiscard]] DataIt upper() const
    {
        return upper_;
    }

    [[nodiscard]] uint64_t Length() const { return view_ ? length_ : points_.size(); }

private:
    std::string file_; // 标识数据属于哪个文件
    DataIt lower_; // 数据视图的下界
    DataIt upper_; // 数据视图的上界
    uint64_t length_;
    std::vector<ScalarPoint> points_;
    bool view_{true};
};

constexpr int lowerIndex = 0;
constexpr int upperIndex = 1;
constexpr int tokenIndex = 2;
}
#endif //CONCEPTDEFS_H
