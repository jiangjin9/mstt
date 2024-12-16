/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#include <algorithm>

#include "TFEventParser.h"
#include "proto/event.pb.h"
#include "Logger.h"

using namespace Insight::Histogram::Parser;
using namespace Insight::Histogram;
using namespace Insight;

bool TFEventParser::ReadRecord(std::string &eventStr, std::ifstream &input) {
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
    memcpy(&length, record.data(), sizeof(uint64_t));
    if (!ReadCheckSumRecord(input, record, length)) {
        return false;
    }
    eventStr = std::string(record.data(), length);
    return true;
}

bool TFEventParser::ParseRecord(std::string &&record) {
    tensorboard::Event event;
    if (!event.ParseFromString(record)) {
        LOG(LogRank::Error) << "Can't convert str to tensorflow event";
        return false;
    }
    uint64_t step = event.step();
    if (!event.has_summary()) {
        return true;
    }
    for (const auto& value : event.summary().value()) {
        std::cout << value.value_case() << "----------------" << std::endl << "kHisto" << tensorboard::Summary::Value::kHisto << std::endl;;
        if (!value.has_histo()) {
            continue;
        }
        // 存储这个文件的相关tag
        tags.insert(value.tag());
        // 获取原始的histo 并存储这些原始数据到tagTohistolines里
        const auto& histogram = value.histo();
        // 由tag 到直方图的每一条线的对应关系存储数据
        if (tagTohistoGraph.find(value.tag()) == tagTohistoGraph.end()) {
            tagTohistoGraph[value.tag()] = HistogramGraph();
        }
        HistogramLine line(step, histogram);
        tagTohistoGraph[value.tag()].AddValue(line);
    }
    return true;
}
