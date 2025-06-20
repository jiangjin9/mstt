/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include "FileParser.h"
#include "Logger.h"
#include "defs/HistoConceptDefs.h"

using namespace Insight::Histogram::Parser;
using namespace Insight::Histogram;
using namespace Insight;

bool FileParser::CheckFilePathVaild(const std::string &filePath) {
    std::uintmax_t sizeLimit = 1 * 1024 * 1024 * 1024;
    if (filePath.empty()) {
        LOG(LogRank::Error) << "File path is empty";
        return false;
    }
    if (!filesystem::exists(filePath)) {
        LOG(LogRank::Error) << "File path  does not exist";
        return false;
    }

    if (filesystem::file_size(filePath) >= sizeLimit) {
        LOG(LogRank::Error) << "File exceeds size limit";
        return false;
    }
    auto readPermission = filesystem::status(filePath).permissions() & filesystem::perms::owner_read;
    if (readPermission == filesystem::perms::none) {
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

bool FileParser::ParseData(const std::string &filePath, uint64_t &offset) {
    std::ifstream file = OpenFileSafe(filePath);
    if (!file.is_open()) {
        LOG(LogRank::Warning) << "Parse data faild, open file error";
        return false;
    }
    file.seekg(static_cast<int64_t>(offset), std::ios::beg);
    std::string recordStr;
    while (file && ReadRecord(recordStr, file)) {
        if (!ParseRecord(std::move(recordStr))) {
            break;
        }
        std::streampos index = file.tellg();
        if (index != -1) {
            offset = index;
        }
    }
    // 读到二进制数据之后转换成tag - graph 的映射方便前端画图
    return true;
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

std::set<std::string> FileParser::GetTags()
{
    return tags;
}

std::map<std::string, HistogramGraph> FileParser::GetTagToHistoGraph()
{
    return tagTohistoGraph;
}
