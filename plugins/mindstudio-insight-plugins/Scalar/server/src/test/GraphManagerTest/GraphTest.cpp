/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include <gtest/gtest.h>
#include <algorithm>
#include "TestUtil.h"
#include "GraphManager/GraphManager.h"

using namespace Insight::Scalar::GraphOp;
using namespace Insight::UnitTest;

class GraphTest : public ::testing::Test {
};

TEST_F(GraphTest, CreateGraph) {
    Graph graph("test");
    EXPECT_EQ("test", graph.GetTag());
}

TEST_F(GraphTest, GetDataFiles) {
    Graph graph("test");
    graph.UpdateData("testFile1", {});
    graph.UpdateData("testFile2", {});
    auto dataFiles = graph.GetDataFiles();
    EXPECT_EQ(dataFiles.size(), 2); // expect 2
    std::sort(dataFiles.begin(), dataFiles.end());
    std::vector<std::string> expect = {"testFile1", "testFile2"};
    auto res = std::includes(expect.begin(), expect.end(), dataFiles.begin(), dataFiles.end());
    EXPECT_TRUE(res);
}

TEST_F(GraphTest, UpdateData) {
    auto graph = Graph("test");
    auto data = GenerateRandomData({0, 100}, {0.1, 0.2}); // gernerator step (0, 100) value range(0.1, 0.2)
    graph.UpdateData("testFile", std::move(data));
    auto dataRes = graph.GetFileData("testFile", 0, -1, DataMode::NORMAL);
    EXPECT_EQ(dataRes.size(), 100);
}