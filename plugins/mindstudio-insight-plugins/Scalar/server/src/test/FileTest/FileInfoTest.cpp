/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */

#include <gtest/gtest.h>
#include <vector>
#include <random>
#include "FileManager/File.h"
#include "Smoother/IRLowSmoother.h"
#include "TestUtil.h"
using namespace Insight::Scalar;
using namespace Insight::Scalar::FileInfo;

namespace Insight::UnitTest {
constexpr double tokenCof = 0.001;

class FileTest : public testing::Test
{
};

TEST_F(FileTest, UpdateData)
{
    constexpr uint32_t dataCount = 100;
    constexpr uint32_t expectPointNum = 101;
    auto data = GenerateRandomData({0, dataCount}, {0.0, 1.0});
    auto file = GetFileInfo("test_file");
    file->UpdateData("train", std::move(data));
    EXPECT_EQ(file->ContainsData("train"), true);
    auto containsTag = file->GetContainsTag();
    EXPECT_EQ(containsTag.size(), 1);
    EXPECT_EQ(containsTag.count("train"), 1);
    auto dataView = file->GetData("train", 0, std::numeric_limits<uint64_t>::max(), DataMode::NORMAL);
    EXPECT_EQ(dataView.size(), 1);
    auto points = dataView[0].GetElements();
    EXPECT_EQ(points.size(), expectPointNum);
}

TEST_F(FileTest, ContainsData)
{
    auto file = GetFileInfoWithData("test", "train");
    EXPECT_EQ(file->ContainsData("train"), true);
}

TEST_F(FileTest, ContainsData_not_exist)
{
    auto file = GetFileInfoWithData("test", "train");
    EXPECT_EQ(file->ContainsData("train1"), false);
}

TEST_F(FileTest, GetContainsTag)
{
    auto file = GetFileInfoWithData("test", "train");
    auto tags = file->GetContainsTag();
    EXPECT_EQ(tags.size(), 1);
    EXPECT_EQ(tags.count("train"), 1);
}

TEST_F(FileTest, Token)
{
    constexpr uint64_t tokenParam = 1024;
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(tokenParam, tokenParam);
    EXPECT_EQ(file->GetTokenCof(), tokenParam * tokenParam* tokenCof);
}

TEST_F(FileTest, Token_param_below_zero)
{
    constexpr double tokenParam = 1024;
    constexpr double invalidParam = -10;
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(-1 * invalidParam, tokenParam);
    EXPECT_EQ(file->GetTokenCof(), 10.24);
    file->UpdateTokenParam(invalidParam, -1);
    EXPECT_EQ(file->GetTokenCof(), 10.24);
    file->UpdateTokenParam(-1, -1);
    EXPECT_EQ(file->GetTokenCof(), 10.24);
}

TEST_F(FileTest, Token_text_log)
{
    constexpr double tokenParam = 100;
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(tokenParam, tokenParam);
    file->SetParseDataType(ParseDataType::TEXT_LOG);
    file->UpdateTokenParam(tokenParam, tokenParam);
    EXPECT_EQ(file->GetTokenCof(), tokenParam * tokenParam * tokenCof);
}

TEST_F(FileTest, GetDataNormal)
{
    constexpr uint64_t dataCount = 100;
    constexpr uint64_t expectSize = 101;
    auto file = GetFileInfoWithData("test", "train", {0, dataCount}, {0, 1});
    auto dataAll = GetFileData(file, "train");
    EXPECT_EQ(dataAll.size(), expectSize);
}

TEST_F(FileTest, GetDataNormal_with_range)
{
    constexpr uint64_t expectSize = 51;
    auto file = GetFileInfoWithData("test", "train", {0, 50}, {0, 1});
    auto dataAll = GetFileData(file, "train");
    EXPECT_EQ(dataAll.size(), expectSize);
}

TEST_F(FileTest, GetDataToken)
{
    constexpr uint64_t tokenParam = 100;
    auto file = GetFileInfoWithData("test", "train");
    file->UpdateTokenParam(tokenParam, tokenParam);
    auto data = GetFileData(file, "train", 0, -1, DataMode::TOKEN);
    constexpr uint64_t expectSize = 101;
    EXPECT_EQ(data.size(), expectSize);
}

TEST_F(FileTest, GetDataToken_with_range)
{
    constexpr uint64_t tokenParam = 100;
    auto file = GetFileInfoWithData("test", "train");
    file->UpdateTokenParam(tokenParam, tokenParam);
    auto data = GetFileData(file, "train", 0, 500, DataMode::TOKEN_NORMAL);
    constexpr uint64_t expectSize = 51;
    EXPECT_EQ(data.size(), expectSize);
}

TEST_F(FileTest, GetDataSmoothing)
{
    auto file = GetFileInfoWithData("test", "train");
    auto smootherParam = std::make_unique<IRSmootherParam>();
    smootherParam->weight_ = 0.3; // 权重设置为0.3
    file->UpdateSmoothingParam("train", std::move(smootherParam));
    auto data = GetFileData(file, "train", 0, -1, DataMode::SMOOTHING);
    constexpr uint64_t expectSize = 101;
    EXPECT_EQ(data.size(), expectSize);
}
}
