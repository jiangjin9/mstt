/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#include <gtest/gtest.h>
#include "defs/ConceptDefs.h"

using namespace Insight::Scalar;

namespace Insight::UnitTest {
class ScalarPointTest : public testing::Test
{
};

TEST_F(ScalarPointTest, CastWallTimeToLocalTime)
{
    ScalarPoint p{0, 0, 1742869634.128};
    EXPECT_EQ(p.GetLocalTime(), "2025-03-25 10:27:14,128");
}

TEST_F(ScalarPointTest, CastWallTimeToLocalTime_with_negative)
{
    ScalarPoint p{0, 0, -1};
    EXPECT_EQ(p.GetLocalTime(), "");
}

TEST_F(ScalarPointTest, CastLocalTimeToWallTime)
{
    ScalarPoint p{0, 0, "2025-03-25 10:27:14,128"};
    constexpr uint64_t expectTimeStamp = 1742869634;
    EXPECT_EQ(static_cast<uint64_t>(p.wallTime_), expectTimeStamp);
}
}
