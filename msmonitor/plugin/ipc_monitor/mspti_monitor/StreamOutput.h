#pragma once

#include <atomic>
#include <condition_variable>
#include <mutex>
#include <set>
#include <regex>
#include <fstream>
#include <unordered_map>
#include <unordered_set>
#include "mspti.h"
#include "thread.h"

namespace dynolog_npu {
namespace ipc_monitor {
class StreamOutput {
public:
    void InitStreamOutput();
    void CloseStreamOutput();
    void StreamOutputRecord(msptiActivity *record);

    bool isStreamOutputMode() const {
        return streamOutputMode_.load();
    }

private:
    std::string GetRecordName(msptiActivity *record);
    // 新增：重建输出文件的方法
    bool ReopenStreamOutputFile();

private:
    std::atomic<bool> streamOutputMode_{false};
    bool streamOutputFileCreated_ = false;
    bool enable_output_ = true;
    std::string streamOutputDir_;
    
    std::vector<std::string> buffer_;
    size_t buffer_max_size_ = 100;
    std::mutex buffer_mtx_;
    void FlushBufferToFile();
    // std::string kernelPatternStr_;
    // std::regex kernelPattern_;
    std::mutex streamOutputMtx_;
    std::ofstream streamOutputFile_;
    std::string streamOutputFilePath_;
    int streamOutputFileFd_ = -1;
    std::unordered_map<std::string, uint32_t> kernelNameIndex_;
    uint32_t nextIndex_ = 0;
    std::string master_ip_;
    std::string ep_size_;

    std::unordered_map<uint16_t, std::unordered_set<uint32_t>> streamTaskCache_;
    std::atomic_uint64_t dispatchCnt{0};
    std::atomic_uint64_t combineCnt{0};
};
}
}
