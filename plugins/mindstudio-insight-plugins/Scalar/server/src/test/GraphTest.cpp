#include "gtest/gtest.h"
#include "GraphManager/GraphManager.h"

using namespace Insight::Scalar;
using namespace Insight::Scalar::Graph;

class GraphTestSuit : public testing::Test {
protected:
    std::vector<ScalarPoint> lossData = {{0, 0.158},
                                         {1, 0.11124},
                                         {2, 0.3124}};
    std::vector<ScalarPoint> lineData = {{0, 0.18},
                                         {1, 0.24},
                                         {2, 0.424}};
};

TEST_F(GraphTestSuit, AddGraph
) {
    GraphManager manager;
    std::vector<ScalarPoint> temp(lossData.begin(), lossData.end());
    manager.UpdateGraphData("loss", "TestA",
                            std::move(temp)
    );
    auto graphPtr = manager.GetGraph("loss");
    EXPECT_NE(graphPtr,
              nullptr);
    EXPECT_EQ(graphPtr
                      ->
                              GetDataFiles()
                      .
                              size(),
              1);
}

TEST_F(GraphTestSuit, GetGraphData
) {
    GraphManager manager;
    std::vector<ScalarPoint> temp(lossData.begin(), lossData.end());
    manager.UpdateGraphData("loss", "TestA",
                            std::move(temp)
    );
    auto data = manager.GetGraphData(<#initializer#>);
    EXPECT_EQ(data
                      .
                              has_value(),
              true);
    EXPECT_EQ(data
                      .
                              value()
                      .filePath_, "TestA");
    EXPECT_EQ(data
                      .
                              value()
                      .tag_, "loss");
    EXPECT_EQ(data
                      .
                              value()
                      .graphData_.
                    size(),
              3);
    EXPECT_EQ(data
                      .
                              value()
                      .graphData_[0].step_, 0);
    EXPECT_FLOAT_EQ(data
                            .
                                    value()
                            .graphData_[0].value_, 0.158);
    auto data2 = manager.GetGraphData(<#initializer#>);
    EXPECT_EQ(data2
                      .
                              has_value(),
              true);
    EXPECT_EQ(data2
                      .
                              value()
                      .graphData_.
                    size(),
              2);
    EXPECT_EQ(data2
                      .
                              value()
                      .graphData_[0].step_, 1);
    EXPECT_FLOAT_EQ(data2
                            .
                                    value()
                            .graphData_[0].value_, 0.11124);
}

TEST_F(GraphTestSuit, GetGraphInfo
) {
    GraphManager manager;
    std::vector<ScalarPoint> temp(lossData.begin(), lossData.end());
    manager.UpdateGraphData("loss", "TestA",
                            std::move(temp)
    );
    std::copy(lossData
                      .
                              begin(), lossData
                                               .
                                                       begin()
                                       + 1,
              std::back_inserter(temp)
    );
    manager.UpdateGraphData("loss", "TestB",
                            std::move(temp)
    );
    std::vector<ScalarPoint> tem2(lineData.begin(), lineData.end());
    manager.UpdateGraphData("line", "TestC",
                            std::move(tem2)
    );
    auto graphMap = manager.GetAllGraphInfo();
    EXPECT_EQ(graphMap
                      .count("loss"), 1);
    EXPECT_EQ(graphMap
                      .count("line"), 1);
    EXPECT_EQ(graphMap["loss"]
                      .
                              size(),
              2);
    EXPECT_EQ(graphMap["loss"][0],
              "TestA");
    EXPECT_EQ(graphMap["line"]
                      .
                              size(),
              1);
    EXPECT_EQ(graphMap["line"][0],
              "TestC");
}