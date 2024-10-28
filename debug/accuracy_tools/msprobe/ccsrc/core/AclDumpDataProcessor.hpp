#pragma once

#include <string>
#include <vector>
#include <queue>

#include "include/ErrorCode.hpp"
#include "base/DebuggerConfig.hpp"
#include "third_party/ACL/AclApi.hpp"

namespace MindStudioDebugger {

constexpr size_t kMaxDataLen = 4ULL * 1024 * 1024 * 1024;

class AclDumpDataProcessor {
public:
    AclDumpDataProcessor(const std::string& path, const std::vector<DebuggerSummaryOption>& opts) :
        dumpPath{path}, hostAnalysisOpts{opts} {};
    ~AclDumpDataProcessor();

    bool IsCompleted() const {return completed;}
    bool ErrorOccurred() const {return errorOccurred;}
    DebuggerErrno PushData(const acldumpChunk *chunk);
    DebuggerErrno DumpToDisk();
    std::string ToString() const;

private:
    DebuggerErrno ConcatenateData();

    std::string dumpPath;
    bool completed{false};
    bool errorOccurred{false};
    size_t totalLen{0};
    size_t headerSegOffset{0};
    size_t headerSegLen{0};
    size_t dataSegOffset{0};
    size_t dataSegLen{0};
    std::queue<std::vector<uint8_t>*> buffer;
    std::vector<DebuggerSummaryOption> hostAnalysisOpts;
};

}

