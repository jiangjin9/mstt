/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#include "LogTextParser.h"
#include <regex>
#include "Logger.h"

using namespace Insight::Scalar;
using namespace Insight::Scalar::Parser;

bool LogTextParser::ReadRecord(std::string &recordStr, std::ifstream &input) {
    getline(input, recordStr);
    return (!input.eof() && !input.bad());
}

bool LogTextParser::ParseRecordToScalar(std::string &&record, std::map<std::string, std::vector<ScalarPoint>> &res) {
    if (record.empty()) {
        return false;
    }
    // parse step information
    int64_t step = 0;
    constexpr size_t MATCH_INDEX = 2;
    constexpr size_t MATCH_INDEX_4 = 4;
    const auto stepRegex = std::regex(R"((step:\[\s(\d+)/) | (iteration\s{5}(\d+)/))");
    if (std::smatch smatch; std::regex_search(record, smatch, stepRegex)) {
        if (smatch.size() > MATCH_INDEX && smatch[MATCH_INDEX].matched) {
            step = std::stoll(smatch[MATCH_INDEX].str());
        }
        if (smatch.size() >MATCH_INDEX_4 && smatch[MATCH_INDEX_4].matched) {
            step = std::stoll(smatch[MATCH_INDEX_4].str());
        }
    } else {
        return true;
    }
    float value = 0;
    const auto lossRegex = std::regex(R"(loss:\s([-+]?\d*\.?\d+([eE][-+]?\d+)?))");
    if (std::smatch smatch; std::regex_search(record, smatch, lossRegex)) {
        if (smatch.size() > MATCH_INDEX && smatch[MATCH_INDEX].matched) {
            value = std::stof(smatch[MATCH_INDEX].str());
        }
    } else {
      return true;
    }
    res[TEXT_DEFAULT_TAG.data()].emplace_back(step, value);
    return true;
}
