/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef VIEW_FILE_GRAPH_H
#define VIEW_FILE_GRAPH_H

#include <vector>
#include <string>
#include <unordered_map>

#include "defs/HistoConceptDefs.h"

using namespace Insight;
namespace Insight::Histogram {
using namespace Insight::Histogram;

/*
*  每个要在前端呈现的界面基本内容
*  包括文件完整路径
*  tag和图的对应关系
*  以及上一次读取的文件位置
*/
class ViewFile {
public:
private: 
    std::string filePath;
    std::streampos lastreadPos;
    // 该文件里tag 和 图的对应关系
    std::unordered_map<std::string, std::vector<HistogramGraph>> tagToHistograms;
};

} // Histogram
#endif //VIEW_FILE_GRAPH_H
