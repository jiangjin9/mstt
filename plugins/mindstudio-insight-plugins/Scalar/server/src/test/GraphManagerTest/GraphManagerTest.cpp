/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include <gtest/gtest.h>
#include "ScalarVisuallyServer.h"
#include "TestUtil.h"
#include "GraphManager/GraphManager.h"

using namespace Insight::Scalar::GraphOp;
using namespace Insight::UnitTest;

class GraphManagerTest : public testing::Test
{
protected:
    void SetUp() override
    {
        auto data1 = GenerateRandomData({0, 100}, {0, 1});
        auto file1 = ScalarVisuallyServer::Instance().AddFile("testFile1");
        graph.UpdateGraphData("test", "testFile1", std::move(data1));
        auto data2 = GenerateRandomData({0, 100}, {0, 1});
        auto file2 = ScalarVisuallyServer::Instance().AddFile("testFile2");
        graph.UpdateGraphData("test2", "testFile2", std::move(data2));
    }

    void TearDown() override
    {
        graph.Reset();
        ScalarVisuallyServer::Instance().Reset();
    }

    GraphManager graph;
};

TEST_F(GraphManagerTest, GetGraphData)
{
    auto data = graph.GetGraphData("test", "testFile1", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(data.size(), 1);
    EXPECT_EQ(data[0].Length(), 102);
}

TEST_F(GraphManagerTest, GetGraphDataWithInvalidTag)
{
    auto data = graph.GetGraphData("test3", "testFile1", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(data.size(), 0);
}

TEST_F(GraphManagerTest, GetGraphDataWithNoExistFile)
{
    auto data = graph.GetGraphData("test", "testFile3", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(data.size(), 0);
}

TEST_F(GraphManagerTest, GetGraph)
{
    auto graphTest = graph.GetGraph("test");
    EXPECT_NE(graphTest, nullptr);
    auto graphTest2 = graph.GetGraph("test3");
    EXPECT_EQ(graphTest2, nullptr);
}

TEST_F(GraphManagerTest, GetGraphNotExist)
{
    auto graphTest = graph.GetGraph("test2");
    EXPECT_NE(graphTest, nullptr);
}

TEST_F(GraphManagerTest, GetAllGraphInfo)
{
    auto graphMap = graph.GetAllGraphInfo();
    EXPECT_EQ(graphMap.size(), 2);
    EXPECT_TRUE(!graphMap["test"].empty());
}

TEST_F(GraphManagerTest, GetFileTags)
{
    std::set<std::string> tagRes;
    graph.GetFileTags("testFile1", tagRes);
    EXPECT_EQ(tagRes.size(), 1);
    graph.GetFileTags("testFile3", tagRes);
    EXPECT_EQ(tagRes.size(), 1);
}

TEST_F(GraphManagerTest, UpdateGraphData)
{
    auto data1 = GenerateRandomData({101, 200}, {1, 2});
    graph.UpdateGraphData("test", "testFile1", std::move(data1));
    auto res = graph.GetGraphData("test", "testFile1", 0, -1, DataMode::NORMAL)[0];
    EXPECT_EQ(res.Length(), 202);
}

TEST_F(GraphManagerTest, UpdateGraphDataWithInvalidTag)
{
    auto data1 = GenerateRandomData({101, 200}, {1, 2});
    EXPECT_NO_THROW(graph.UpdateGraphData("test4", "testFile3", std::move(data1)));
}

TEST_F(GraphManagerTest, UpdateGraphDataWithNoExistFile)
{
    auto data1 = GenerateRandomData({101, 200}, {1, 2});
    EXPECT_NO_THROW(graph.UpdateGraphData("test", "testFile3", std::move(data1)));
}

TEST_F(GraphManagerTest, UpdateSoomthingParam)
{
    graph.UpdateGraphSmoothingParam("test2", "testFile1" ,std::make_unique<SmoothingParamBase>());
    auto params = std::make_unique<IRSmootherParam>();
    params->algorithm_ = "smoothing";
    params->weight_ = 0.5;
    graph.UpdateGraphSmoothingParam("test", "testFile1", std::move(params));
}
