/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#include "FileParser.h"
#include "Logger.h"
#include "defs/ConceptDefs.h"

using namespace Insight::Scalar::Parser;
using namespace Insight::Scalar;
using namespace Insight;

bool FileParser::CheckFilePathVaild(const std::string &filePath) {
    if (filePath.empty()) {
        LOG(LogRank::Error) << "File path is empty";
        return false;
    }
    if (!fs::exists(filePath)) {
        LOG(LogRank::Error) << "File path  does not exist";
        return false;
    }
    auto readPermission = fs::status(filePath).permissions() & fs::perms::owner_read;
    if (readPermission == fs::perms::none) {
        LOG(LogRank::Error) << "File not permit to read";
        return false;
    }
    return true;
}

std::ifstream FileParser::OpenFileSafe(const std::string &filePath) {
    std::ifstream file;
    file.setstate(std::ios::badbit);
    if (!CheckFilePathVaild(filePath)) {
        LOG(LogRank::Error) << "Open file failed";
        return file;
    }
    file = std::ifstream(filePath, std::ios::in | std::ios::binary);
    return file;
}

std::map<std::string, std::vector<ScalarPoint> > FileParser::ParserData(const std::string &filePath, uint64_t &offset) {
    std::map<std::string, std::vector<ScalarPoint> > data;
    std::ifstream file = OpenFileSafe(filePath);
    if (!file.is_open()) {
        LOG(LogRank::Warning) << "Parse data faild, open file error";
        return data;
    }
    file.seekg(static_cast<int64_t>(offset), std::ios::beg);
    std::string recordStr;
    while (file && ReadRecord(recordStr, file)) {
        if (!ParseRecordToScalar(std::move(recordStr), data)) {
            break;
        }
        std::streampos index = file.tellg();
        if (index != -1) {
            offset = index;
        }
    }
    return data;
}

bool FileParser::ReadCheckSumRecord(std::ifstream &input, std::vector<char> &buffer, size_t size) {
    if (!input) {
        return false;
    }
    if (size > std::numeric_limits<int64_t>::max()) {
        LOG(LogRank::Error) << "Read data exceed limit";
        return false;
    }

    buffer.clear();
    buffer.resize(size + 1);
    input.read(buffer.data(), static_cast<int64_t>(size));
    if (input.gcount() != size) {
        return false;
    }
    uint32_t ccrc = 0;
    input.read(reinterpret_cast<char *>(&ccrc), sizeof(uint32_t));
    if (input.gcount() != sizeof(uint32_t)) {
        return false;
    }
    return true;
}
