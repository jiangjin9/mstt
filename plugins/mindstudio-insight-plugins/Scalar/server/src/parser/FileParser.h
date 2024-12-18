/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef FILEPARSER_H
#define FILEPARSER_H

#include <cstdint>
#include <fstream>
#include <optional>
#include <vector>
#include <map>
#include <set>
#include "defs/ConceptDefs.h"

namespace Insight::Scalar::Parser {
/**
 * @brief  This base class of data file parser
 */
class FileParser {
public:
    FileParser() : type_(ParseDataType::Unknown) {}

    /**
     * @brief open file stream safely
     * @param filePath
     * @return
     */
    std::ifstream OpenFileSafe(const std::string &filePath);
    /**
     *
     * @param filePath
     * @param[in/out] offset file read offset, update after parsed
     * @return
     */
    std::map<std::string, std::vector<ScalarPoint>> ParserData(const std::string &filePath,
                                                               uint64_t &offset);
    virtual bool ReadRecord(std::string &recordStr, std::ifstream &input) = 0;
    virtual bool ParseRecordToScalar(std::string &&record, std::map<std::string, std::vector<ScalarPoint>> &res) = 0;
    static bool ReadCheckSumRecord(std::ifstream &input, std::vector<char> &buffer, size_t size);
    virtual ~FileParser() = default;
private:
    bool CheckFilePathVaild(const std::string &filePath);

public:
    ParseDataType type_;
};
}

#endif //FILEPARSER_H
