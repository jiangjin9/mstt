/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
*/
#ifndef BOARD_HISTOGRAM_VIEW_GRAPH_H
#define BOARD_HISTOGRAM_VIEW_GRAPH_H

#include <vector>
#include <string>
#include <unordered_map>

#include "defs/HistoConceptDefs.h"

using namespace Insight;
namespace Insight::Histogram {
using namespace Insight::Histogram;

/*
*  这个类是关于界面呈现的所有数据的综合存储，包括从文件到tag 以及从tag到每一张图的对应
*  当文件或者路径有变更时，由 管理类进行更新
*/
class HistogramViewGraphs {
public:
private:
    void AddFilePathToTag();
    void AddTagToHistogram();
    void Reset();

    // 在界面上呈现的数据映射关系 文件 - tag - 图，调用parser的时候更新
    std::unordered_map<std::string, std::vector<std::string>> filePathToTag;
    std::unordered_map<std::string, std::vector<HistogramViewGraphs>> tagToHistograms;
};

} // Histogram
#endif //BOARD_HISTOGRAM_VIEW_GRAPH_H