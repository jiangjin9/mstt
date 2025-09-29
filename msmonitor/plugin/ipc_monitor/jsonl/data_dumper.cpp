#include <unistd.h>

#include <vector>
#include <map>
#include <sys/types.h>
#include <sys/stat.h>
#include "utils.h"
#include "data_dumper.h"

namespace dynolog_npu {
namespace ipc_monitor {
DataDumper::DataDumper() : path_(""), start_(false), init_(false) {}

DataDumper::~DataDumper()
{
    UnInit();
}

void DataDumper::Init(const std::string &path, size_t capacity = kDefaultRingBuffer)
{
    path_ = path;
    data_chunk_buf_.Init(capacity);
    init_.store(true);
}

void DataDumper::UnInit()
{
    if (init_.load()) {
        data_chunk_buf_.UnInit();
        init_.store(false);
        start_.store(false);
        for (auto &f : fd_map_) {
            if (f.second != nullptr) {
                fclose(f.second);
                f.second = nullptr;
            }
        }
        fd_map_.clear();
    }
}

void DataDumper::Start()
{
    if (!init_.load() || Thread::Start() != 0) {
        return;
    }
    start_.store(true);
}

void DataDumper::Stop()
{
    if (start_.load() == true) {
        start_.store(false);
        Thread::Stop();
    }
    Flush();
}

void DataDumper::GatherAndDumpData()
{
    std::string data;
    uint64_t batchSize = 0;
    while (batchSize < kBatchMaxLen) {
        std::unique_ptr<nlohmann::json> json = nullptr;
        if (!data_chunk_buf_.Pop(json) || json == nullptr) {
            break;
        }
        std::string encodeData = json->dump() + "\n";
        batchSize += encodeData.size();
        data.append(std::move(encodeData));
    }
    if (data.size() > 0) {
        static bool create_flag = true;
        if (create_flag) {
            create_flag = !Utils::CreateDir(this->path_);
        }
        Dump(data);
    }
}

void DataDumper::Run()
{
    for (;;) {
        if (!start_.load()) {
            break;
        }
        if (data_chunk_buf_.Size() > kNotifyInterval) {
            GatherAndDumpData();
        } else {
            usleep(kMaxWaitTimeUs);
        }
    }
}

void DataDumper::Flush()
{
    while (data_chunk_buf_.Size() != 0) {
        GatherAndDumpData();
    }
}

void DataDumper::Report(std::unique_ptr<nlohmann::json> data)
{
    if (C10_UNLIKELY(!start_.load() || data == nullptr)) {
        return;
    }
    data_chunk_buf_.Push(std::move(data));
}

void DataDumper::Dump(const std::string &data)
{
    FILE *fd = nullptr;
    const std::string dump_file = path_;
    auto iter = fd_map_.find(dump_file);
    if (iter == fd_map_.end()) {
        if (!PathUtils::IsFileExist(dump_file) && !PathUtils::CreateFile(dump_file)) {
            LOG(ERROR) << "DataDumper cerate file failed: " << dump_file;
            continue;
        }
        fd = fopen(dump_file.c_str(), "ab");
        if (fd == nullptr) {
            LOG(ERROR) << "DataDumper open file failed: " << dump_file;
            continue;
        }
        fd_map_.insert({ dump_file, fd });
    } else {
        fd = iter->second;
    }
    fwrite(data.data(), sizeof(char), data.size(), fd);
}
} // ipc_monitor
} // dynolog_npu
