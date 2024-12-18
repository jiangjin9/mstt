/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef SUMMARYPARSER_H
#define SUMMARYPARSER_H

#include "FileParser.h"
#include <mindspore_summary.pb.h>

namespace Insight::Scalar::Parser {

class SummaryParser : public FileParser {
public:
    SummaryParser() {
        type_ = ParseDataType::MindSpore_Summary;
    }

    bool ReadRecord(std::string &eventStr, std::ifstream &input) override;

    bool ParseRecordToScalar(std::string &&record, std::map<std::string, std::vector<ScalarPoint>> &res) override;

    ~SummaryParser() override = default;

private:
    /**
     * @brief check event wether contains scalar data
     * @param event
     * @return
     */
    static bool EventContainsScalar(const mindspore::irpb::Event &event);
};

}

#endif //SUMMARYPARSER_H
