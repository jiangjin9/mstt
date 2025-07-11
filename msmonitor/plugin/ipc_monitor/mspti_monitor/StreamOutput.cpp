#include "StreamOutput.h"

#include <nlohmann/json.hpp>
#include <glog/logging.h>
#include <regex>
#include <fstream>
#include <fcntl.h>
#include <unistd.h>
#include <sys/file.h>
#include <cstring>
#include "mspti.h"

namespace dynolog_npu {
namespace ipc_monitor {

const std::string MoeDispatchName = "MoeDistributeDispatch";
const std::string MoeCombineName = "MoeDistributeCombine";

void StreamOutput::InitStreamOutput() {
    const char* outputPathEnv = std::getenv("MSMONITOR_OUTPUT_PATH");
    if (!outputPathEnv || std::strlen(outputPathEnv) == 0) {
        streamOutputMode_.store(false);
        LOG(ERROR) << "Not found valid environment variable MSMONITOR_OUTPUT_PATH, "
                   << "Msmonitor output mode stays off. ";
        return;
    }

    std::string newDir = outputPathEnv;
    if (!PathUtils::DirPathCheck(newDir)) {
        LOG(ERROR) << "Invalid MSMONITOR_OUTPUT_PATH: " << newDir;
        streamOutputMode_.store(false);
        return;
    }

    const char* master_ip_env = std::getenv("MASTER_IP");
    if (master_ip_env) {
        master_ip_ = master_ip_env;
    } else {
        master_ip_ = "";
        LOG(WARNING) << "MASTER_IP environment variable not set, "
                     << "will use empty string for master_ip";
    }

    const char* ep_size_env = std::getenv("EP_WORLD_SIZE");
    if (ep_size_env) {
        ep_size_ = ep_size_env;
    } else {
        ep_size_ = "";
        LOG(WARNING) << "EP_WORLD_SIZE environment variable not set, "
                     << "will use empty string for nranks";
    }

    const char* disableDumpEnv = std::getenv("MSMONITOR_DISABLE_DUMP");
    if (disableDumpEnv && strcasecmp(disableDumpEnv, "true") == 0) {
        enable_output_ = false;
        LOG(WARNING) << "MSMONITOR_DISABLE_DUMP is set to true, stream output will be disabled.";
    } else {
        enable_output_ = true;
    }

    streamOutputDir_ = std::move(newDir);
    streamOutputMode_.store(true);
    streamOutputFileCreated_ = false;
    streamOutputFileFd_ = -1;
    kernelNameIndex_.clear();
    nextIndex_ = 0;
}

void StreamOutput::CloseStreamOutput() {
    std::lock_guard<std::mutex> lock(streamOutputMtx_);
    if (streamOutputFileCreated_) {
        // 先刷新缓冲区
        if (streamOutputFile_.is_open()) {
            streamOutputFile_.flush();
        }

        // 解锁文件
        if (streamOutputFileFd_ != -1) {
            if (::flock(streamOutputFileFd_, LOCK_UN) == -1) {
                LOG(ERROR) << "Failed to unlock file: " << strerror(errno);
            }
        }

        // 关闭文件流
        if (streamOutputFile_.is_open()) {
            streamOutputFile_.close();
        }

        // 关闭文件描述符
        if (streamOutputFileFd_ != -1) {
            if (::close(streamOutputFileFd_) == -1) {
                LOG(ERROR) << "Failed to close file: " << strerror(errno);
            }
            streamOutputFileFd_ = -1;
        }

        streamOutputFileCreated_ = false;
    }
}

std::string StreamOutput::GetRecordName(msptiActivity *record) {
    if (!record) return "";
    switch (record->kind) {
        case MSPTI_ACTIVITY_KIND_KERNEL: {
            auto* kernel = reinterpret_cast<msptiActivityKernel*>(record);
            if (!kernel->name) return "";

            std::string name = kernel->name;
            if (name.empty()) {
                LOG(ERROR) << "[DEBUG][StreamOutput::GetRecordName] get empty kernel name";
                return "";
            }
            std::string type = kernel->type;
            // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] kernel name: " << name << ", type: " << type << ", stream: " << kernel->ds.streamId;
            if (type == "KERNEL_AICPU") {
                // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] kernel name: " << name << ", type: " << type << ", stream: " << kernel->ds.streamId;
                uint32_t intName = 0;
                if (!Str2Uint32(intName, name)) {
                    // LOG(WARNING) << "[DEBUG][StreamOutput::GetRecordName] get invalid task id: " << name;
                    return "";
                }
                // unaging flag
                if ((intName >> 16) == 1) {
                    return "";
                }
                uint32_t taskId = intName & 0xFFFF;
                auto it = streamTaskCache_.find(kernel->ds.streamId);
                if (it == streamTaskCache_.end()) {
                    streamTaskCache_[kernel->ds.streamId].insert(taskId);
                    // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] stream id: " << kernel->ds.streamId << ", name: " << name;
                    return "";
                }
                if (it->second.find(taskId) == it->second.end()) {
                    it->second.insert(taskId);
                    // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] stream id: " << kernel->ds.streamId << ", new name: " << name;
                    return "";
                }
                // if (it->second.size() > 50) {
                    // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] stream id: " << kernel->ds.streamId << ", name: " << name << " size large than 50";
                    // return "";
                // }
                // LOG(INFO) << "[DEBUG][StreamOutput::GetRecordName] stream id: " << kernel->ds.streamId << ", name: " << name << ", size: " << it->second.size();
                if(dispatchCnt.load() <= combineCnt.load()) {
                    dispatchCnt.fetch_add(1);
                    return MoeDispatchName;
                } else {
                    combineCnt.fetch_add(1);
                    return MoeCombineName;
                }
                return "";
                // uint32_t dispatchCount = 0;
                // uint32_t combineCount = 0;

                // auto dispatchIt = kernelNameIndex_.find("MoeDistributeDispatch");
                // if (dispatchIt != kernelNameIndex_.end()) {
                //     dispatchCount = dispatchIt->second + 1; // 因为索引从0开始，所以+1
                // }

                // auto combineIt = kernelNameIndex_.find("MoeDistributeCombine");
                // if (combineIt != kernelNameIndex_.end()) {
                //     combineCount = combineIt->second + 1; // 因为索引从0开始，所以+1
                // }

                // // 如果两个都没有，或者数量一样，返回MoeDistributeDispatch
                // if (dispatchCount == 0 && combineCount == 0) {
                //     return "MoeDistributeDispatch";
                // } else if (dispatchCount == combineCount) {
                //     return "MoeDistributeDispatch";
                // } else if (dispatchCount > combineCount) {
                //     return "MoeDistributeCombine";
                // } else {
                //     return "MoeDistributeDispatch";
                // }
            }
            // LOG(ERROR) << "[DEBUG][StreamOutput::GetRecordName] kernel name: " << name;
            // if (name.find("groupedmatmul") != std::string::npos || name.find("GroupedMatmul") != std::string::npos) {
            //     // 根据kernelNameIndex_中的数量决定返回哪个名称
            //     uint32_t dispatchCount = 0;
            //     uint32_t combineCount = 0;

            //     auto dispatchIt = kernelNameIndex_.find("MoeDistributeDispatch");
            //     if (dispatchIt != kernelNameIndex_.end()) {
            //         dispatchCount = dispatchIt->second + 1; // 因为索引从0开始，所以+1
            //     }

            //     auto combineIt = kernelNameIndex_.find("MoeDistributeCombine");
            //     if (combineIt != kernelNameIndex_.end()) {
            //         combineCount = combineIt->second + 1; // 因为索引从0开始，所以+1
            //     }

            //     // 如果两个都没有，或者数量一样，返回MoeDistributeDispatch
            //     if (dispatchCount == 0 && combineCount == 0) {
            //         return "MoeDistributeDispatch";
            //     } else if (dispatchCount == combineCount) {
            //         return "MoeDistributeDispatch";
            //     } else if (dispatchCount > combineCount) {
            //         return "MoeDistributeCombine";
            //     } else {
            //         return "MoeDistributeDispatch";
            //     }
            // }
            // if (name.find("MoeDistributeCombine") != 0 &&
            //     name.find("MoeDistributeDispatch") != 0) {
            //     return "";
            // }
            // size_t pos = name.find('_');
            // if (pos != std::string::npos) {
            //     return name.substr(0, pos);
            // }
            // return name;
        }
        default:
            return "";
    }
}

void StreamOutput::StreamOutputRecord(msptiActivity *record) {
    if (!streamOutputMode_.load() || !record) {
        return;
    }
    //LOG(ERROR) << "[DEBUG-1-1][StreamOutput::StreamOutputRecord] Before GetRecordName";
    std::string kernelName = GetRecordName(record);
    if (kernelName.empty()) return;
    //LOG(ERROR) << "[DEBUG][StreamOutput::StreamOutputRecord] After GetRecordName";
    std::lock_guard<std::mutex> lock(streamOutputMtx_);

    if (!streamOutputMode_.load()) return;

    if (!streamOutputFileCreated_) {
        // LOG(ERROR) << "[DEBUG-1-2][StreamOutput::StreamOutputRecord] Init output file";
        int pid = GetProcessId();
        int rankId = GetRankId();

        char hostname[256] = {0};
        if (gethostname(hostname, sizeof(hostname)) != 0) {
            strncpy(hostname, "unknown_host", sizeof(hostname)-1);
            hostname[sizeof(hostname)-1] = '\0';
            LOG(ERROR) << "Failed to get hostname, using default";
        }

        char fileName[256] = {0};
        snprintf(fileName, sizeof(fileName), "msmonitor_%s_%d_%d.jsonl",
                hostname, rankId, pid);

        std::string filePath = streamOutputDir_ + "/" + fileName;

        // 打开文件描述符
        int fd = ::open(filePath.c_str(), O_WRONLY | O_CREAT | O_APPEND, 0644);
        if (fd == -1) {
            LOG(ERROR) << "Failed to open file: " << filePath
                       << ", error: " << strerror(errno);
            streamOutputMode_.store(false);
            return;
        }

        // 设置文件锁
        if (::flock(fd, LOCK_EX | LOCK_NB) == -1) {
            LOG(ERROR) << "Failed to lock file: " << filePath
                       << ", error: " << strerror(errno);
            ::close(fd);
            streamOutputMode_.store(false);
            return;
        }

        // 将文件描述符关联到文件流
        streamOutputFile_.open(filePath, std::ios::out | std::ios::app);
        if (!streamOutputFile_.is_open()) {
            LOG(ERROR) << "Failed to open file stream: " << filePath;
            ::flock(fd, LOCK_UN);
            ::close(fd);
            streamOutputMode_.store(false);
            return;
        }

        streamOutputFileFd_ = fd;
        streamOutputFilePath_ = filePath;
        streamOutputFileCreated_ = true;
        // LOG(ERROR) << "[DEBUG-1-3][StreamOutput::StreamOutputRecord] output file created";
    }
    // 安全构建 JSON 对象
    // LOG(ERROR) << "[DEBUG-1-4][StreamOutput::StreamOutputRecord] Before writting into file";
    nlohmann::json j;
    switch (record->kind) {
        case MSPTI_ACTIVITY_KIND_KERNEL: {
            auto kernel = reinterpret_cast<msptiActivityKernel*>(record);
            j["kind"] = "comm";
            j["start"] = static_cast<uint64_t>(kernel->start);
            j["end"] = static_cast<uint64_t>(kernel->end);
            j["name"] = kernelName;

            // uint32_t index = 0;
            // auto it = kernelNameIndex_.find(kernelName);
            // if (it == kernelNameIndex_.end()) {
            //     // 新的 kernel name，分配新索引
            //     index = nextIndex_;
            //     kernelNameIndex_[kernelName] = nextIndex_;
            //     nextIndex_++;
            // } else {
            //     // 已知的 kernel name，索引递增
            //     index = it->second + 1;
            //     kernelNameIndex_[kernelName] = index;
            // }
            // j["index"] = index;
            if (kernelName == MoeDispatchName) {
                j["index"] = dispatchCnt.load();
            } else if (kernelName == MoeCombineName) {
                j["index"] = combineCnt.load();
            }
            j["master_ip"] = master_ip_;
            j["nranks"] = ep_size_;

            break;
        }
        default: {
            break;
        }
    }

    if (!enable_output_) {
        return;
    }

    try {
        streamOutputFile_ << j.dump() << std::endl;
    } catch (const std::exception& e) {
        LOG(ERROR) << "JSON dump failed: " << e.what();
    }
    //LOG(ERROR) << "[DEBUG-1-4][StreamOutput::StreamOutputRecord] After writting into file";

    // 错误处理
    if (streamOutputFile_.fail()) {
        LOG(ERROR) << "Write failed, disabling stream output";

        // 清理资源
        if (streamOutputFileFd_ != -1) {
            ::flock(streamOutputFileFd_, LOCK_UN);
            ::close(streamOutputFileFd_);
            streamOutputFileFd_ = -1;
        }

        if (streamOutputFile_.is_open()) {
            streamOutputFile_.close();
        }

        streamOutputMode_.store(false);
        streamOutputFileCreated_ = false;
    }
}
}
}
