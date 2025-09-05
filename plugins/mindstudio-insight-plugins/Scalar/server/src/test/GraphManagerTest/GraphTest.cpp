/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include <gtest/gtest.h>
#include <algorithm>
#include "ScalarVisuallyServer.h"
#include "TestUtil.h"
#include "GraphManager/GraphManager.h"

using namespace Insight::Scalar::GraphOp;
using namespace Insight::UnitTest;

class GraphTest : public ::testing::Test
{
    void TearDown() override
    {
        ScalarVisuallyServer::Instance().Reset();
    }
};

TEST_F(GraphTest, CreateGraph)
{
    Graph graph("test");
    EXPECT_EQ("test", graph.GetTag());
}

TEST_F(GraphTest, GetDataFiles)
{
    Graph graph("test");
    graph.UpdateData("testFile1", {});
    graph.UpdateData("testFile2", {});
    auto dataFiles = graph.GetDataFiles();
    EXPECT_EQ(dataFiles.size(), 2); // expect 2
    std::sort(dataFiles.begin(), dataFiles.end());
    std::vector<std::string> expect = {"testFile1", "testFile2"};
    auto res = std::includes(expect.begin(), expect.end(), dataFiles.begin(), dataFiles.end());
    EXPECT_TRUE(res);
    Graph graph2("test2");
    EXPECT_TRUE(graph2.GetDataFiles().empty());
}

TEST_F(GraphTest, UpdateData)
{
    auto graph = Graph("test");
    auto data = GenerateRandomData({0, 100}, {0.1, 0.2}); // gernerator step (0, 100) value range(0.1, 0.2)
    auto file = ScalarVisuallyServer::Instance().AddFile("testFile");
    graph.UpdateData("testFile", std::move(data));
    auto dataRes = graph.GetFileData("testFile", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes.size(), 1);
    EXPECT_EQ(dataRes[0].Length(), 102);
    auto data2 = GenerateRandomData({0, 100}, {0.1, 0.2}); // gernerator step (0, 100) value range(0.1, 0.2)
    graph.UpdateData("testFile2", std::move(data2));
    auto dataRes2 = graph.GetFileData("testFile2", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes2.size(), 0);
}

TEST_F(GraphTest, AddFile)
{
    auto graph = Graph("test");
    graph.AddFile("file");
    EXPECT_EQ(graph.GetDataFiles().size(), 1);
}

TEST_F(GraphTest, InnerFile)
{
    auto graph = Graph("test");
    graph.AddFile("file");
    EXPECT_TRUE(graph.InnerFile("file"));
    EXPECT_FALSE(graph.InnerFile("file2"));
}

TEST_F(GraphTest, UpdateSoomthing)
{
    auto graph = Graph("test");
    auto data = GenerateRandomData({0, 100}, {0.1, 0.2}); // gernerator step (0, 100) value range(0.1, 0.2)
    auto file = ScalarVisuallyServer::Instance().AddFile("testFile");
    graph.UpdateData("testFile", std::move(data));
    EXPECT_NO_THROW(graph.UpdateSmoothingParam("testFile", std::make_unique<SmoothingParamBase>()));
    auto params = std::make_unique<IRSmootherParam>();
    params->algorithm_ = "smoothing";
    params->weight_ = 0.5;
    graph.UpdateSmoothingParam("testFile", std::move(params));
    auto params2 = std::make_unique<IRSmootherParam>();
    params2->algorithm_ = "smoothing";
    params2->weight_ = 0.5;
    graph.UpdateSmoothingParam("testFile2", std::move(params2));
}

TEST_F(GraphTest, GetFileData)
{
    auto graph = Graph("test");
    auto data = GenerateRandomData({0, 100}, {0.1, 0.2}); // gernerator step (0, 100) value range(0.1, 0.2)
    auto file = ScalarVisuallyServer::Instance().AddFile("testFile");
    graph.UpdateData("testFile", std::move(data));
    auto dataRes = graph.GetFileData("testFile", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes.size(), 1);
    EXPECT_EQ(dataRes[0].Length(), 102);
    auto dataRes2 = graph.GetFileData("testFile2", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes2.size(), 0);
    graph.AddFile("testFile2");
    auto dataRes3 = graph.GetFileData("testFile2", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes3.size(), 0);
}

TEST_F(GraphTest, DelFile)
{
    auto graph = Graph("test");
    graph.AddFile("testFile1");
    graph.AddFile("testFile2");
    graph.DelFile("testFile1");
    EXPECT_EQ(graph.GetDataFiles().size(), 1);
}
