/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include "proto/mindspore_summary.pb.h"
#include "Logger.h"
#include "MindsporeParser.h"

using namespace Insight::Histogram::Parser;
using namespace Insight::Histogram;
using namespace Insight;

bool MindsporeParser::ReadRecord(std::string &eventStr, std::ifstream &input) {
    /*
     *  The structure of tf event file:
     *  | data length | CRC sum  | pb data | CRC sum  |
     *  | uint64_t    | uint32_t | ....    | uint32_t |
     */
    std::vector<char> record;
    if (!ReadCheckSumRecord(input, record, sizeof(uint64_t))) {
        return false;
    }
    uint64_t length = 0;
#ifdef _WIN32
    memcpy_s(&length, sizeof(length), record.data(), sizeof(uint64_t));
#else
    length = *(uint64_t *)record.data();
#endif
    if (!ReadCheckSumRecord(input, record, length)) {
        return false;
    }
    eventStr = std::string(record.data(), length);
    return true;
}

bool MindsporeParser::ParseRecord(std::string &&record) {
    mindspore::irpb::Event event;
    if (!event.ParseFromString(record)) {
        LOG(LogRank::Error) << "Can't convert str to tensorflow event";
        return false;
    }
    uint64_t step = event.step();
    if (!event.has_summary()) {
        return true;
    }
    for (const auto& value : event.summary().value()) {
        if (!value.has_histogram()) {
            continue;
        }
        // 存储这个文件的相关tag
        tags.insert(value.tag());
        // 获取原始的histo 并存储这些原始数据到tagTohistolines里
        const auto& histogram = value.histogram();
        // 由tag 到直方图的每一条线的对应关系存储数据
        // 如果这个tag到图的对应关系没有，就新建一个
        if (tagTohistoGraph.find(value.tag()) == tagTohistoGraph.end()) {
            tagTohistoGraph[value.tag()] = HistogramGraph();
        }
        HistogramLine line(step, histogram);
        tagTohistoGraph[value.tag()].AddValue(line);
    }
    return true;
}

