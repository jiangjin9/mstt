#pragma once

#include <string>
#include <vector>
#include <queue>

#include "include/ErrorCode.hpp"
#include "base/DebuggerConfig.hpp"

namespace MindStudioDebugger {

constexpr size_t kMaxDataLen = 4 * 1024 * 1024 * 1024;

class AclDumpDataProcessor {
public:
    AclDumpDataProcessor(const std::string& path, const std::vector<DebuggerSummaryOption>& opts) :
        dumpPath{path}, hostAnalysisOpts{opts} {};
    ~AclDumpDataProcessor();

    bool IsCompleted() {return completed;}
    DebuggerErrno PushData(const acldumpChunk *chunk);
    DebuggerErrno DumpToDisk();
    std::string ToString();

private:
    DebuggerErrno ConcatenateData();

    std::string dumpPath;
    bool completed{false};
    size_t totalLen{0};
    size_t dataOffset{0};
    std::queue<std::vector<uint8_t>*> buffer;
    std::vector<DebuggerSummaryOption> hostAnalysisOpts;
};

}

