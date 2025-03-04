#include "MsptiMonitor.h"

#include <unistd.h>
#include <unordered_map>
#include <nlohmann/json.hpp>
#include <glog/logging.h>
#include "DynoLogNpuMonitor.h"

namespace {
constexpr size_t ALIGN_SIZE = 8;
constexpr size_t DEFAULT_BUFFER_SIZE = 8 * 1024 * 1024;
constexpr size_t MAX_BUFFER_SIZE = 256 * 1024 * 1024;
constexpr uint32_t MAX_ALLOC_CNT = MAX_BUFFER_SIZE / DEFAULT_BUFFER_SIZE;

void *MsptiMalloc(size_t size, size_t alignment)
{
    if (alignment > 0) {
        size = (size + alignment - 1) / alignment * alignment;
    }
#if defined(_POSIX_C_SOURCE) && _POSIX_C_SOURCE >= 200112L
    void *ptr = nullptr;
    if (posix_memalign(&ptr, alignment, size) != 0) {
        ptr = nullptr;
    }
    return ptr;
#else
    return malloc(size);
#endif
}

void MsptiFree(uint8_t *ptr)
{
    if (ptr != nullptr) {
        free(ptr);
    }
}

std::string ConstructMarkerMessage(const msptiActivityMarker& marker)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Marker";
    jsonMsg["name"] = marker.name;
    jsonMsg["flag"] = marker.flag;
    jsonMsg["sourceKind"] = marker.sourceKind;
    jsonMsg["timestamp"] = marker.timestamp;
    jsonMsg["id"] = marker.id;
    jsonMsg["objectId"]["processId"] = marker.objectId.pt.processId;
    jsonMsg["objectId"]["threadId"] = marker.objectId.pt.threadId;
    return jsonMsg.dump();
}

std::string ConstructKernelMessage(const msptiActivityKernel& kernel)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Kernel";
    jsonMsg["name"] = kernel.name;
    jsonMsg["start"] = kernel.start;
    jsonMsg["end"] = kernel.end;
    jsonMsg["deviceId"] = kernel.ds.deviceId;
    jsonMsg["streamId"] = kernel.ds.streamId;
    return jsonMsg.dump();
}

std::string ConstructHcclMessage(const msptiActivityHccl& hccl)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Hccl";
    jsonMsg["name"] = hccl.name;
    jsonMsg["commName"] = hccl.commName;
    jsonMsg["start"] = hccl.start;
    jsonMsg["end"] = hccl.end;
    jsonMsg["bandWidth"] = hccl.bandWidth;
    jsonMsg["deviceId"] = hccl.ds.deviceId;
    jsonMsg["streamId"] = hccl.ds.streamId;
    return jsonMsg.dump();
}

std::string ConstructApiMessage(const msptiActivityApi& api)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Api";
    jsonMsg["name"] = api.name;
    jsonMsg["start"] = api.start;
    jsonMsg["end"] = api.end;
    jsonMsg["processId"] = api.pt.processId;
    jsonMsg["threadId"] = api.pt.threadId;
    return jsonMsg.dump();
}

std::string ConstructMemoryMessage(const msptiActivityMemory& memory)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Memory";
    jsonMsg["optype"] = (memory.memoryOperationType == MSPTI_ACTIVITY_MEMORY_OPERATION_TYPE_ALLOCATATION? "alloc" : "free");
    jsonMsg["memoryKind"] = static_cast<int32_t>(memory.memoryKind);
    jsonMsg["start"] = memory.start;
    jsonMsg["end"] = memory.end;
    jsonMsg["address"] = memory.address;
    jsonMsg["bytes"] = memory.bytes;
    jsonMsg["processId"] = memory.processId;
    jsonMsg["deviceId"] = memory.deviceId;
    jsonMsg["streamId"] = memory.streamId;
    return jsonMsg.dump();
}

std::string ConstructMemsetMessage(const msptiActivityMemset& memset)
{
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Memset";
    jsonMsg["value"] = memset.value;
    jsonMsg["bytes"] = memset.bytes;
    jsonMsg["start"] = memset.start;
    jsonMsg["end"] = memset.end;
    jsonMsg["deviceId"] = memset.deviceId;
    jsonMsg["streamId"] = memset.streamId;
    jsonMsg["isAsync"] = static_cast<int32_t>(memset.isAsync);
    return jsonMsg.dump();
}

std::string ConstructMemcpyMessage(const msptiActivityMemcpy& memcpy)
{
    static const std::unordered_map<msptiActivityMemcpyKind, const char*> memcpyKindMap = {
        {MSPTI_ACTIVITY_MEMCPY_KIND_UNKNOWN, "UNKNOWN"},
        {MSPTI_ACTIVITY_MEMCPY_KIND_HTOH, "HTOH"},
        {MSPTI_ACTIVITY_MEMCPY_KIND_HTOD, "HTOD"},
        {MSPTI_ACTIVITY_MEMCPY_KIND_DTOH, "DTOH"},
        {MSPTI_ACTIVITY_MEMCPY_KIND_DTOD, "DTOD"},
        {MSPTI_ACTIVITY_MEMCPY_KIND_DEFAULT, "DEFAULT"}
    };

    auto memcpyKindIter = memcpyKindMap.find(memcpy.copyKind);
    auto memcpyKind = (memcpyKindIter != memcpyKindMap.end() ? memcpyKindIter->second : "INVALID");
    nlohmann::json jsonMsg;
    jsonMsg["kind"] = "Memcpy";
    jsonMsg["memcpyKind"] = memcpyKind;
    jsonMsg["bytes"] = memcpy.bytes;
    jsonMsg["start"] = memcpy.start;
    jsonMsg["end"] = memcpy.end;
    jsonMsg["deviceId"] = memcpy.deviceId;
    jsonMsg["streamId"] = memcpy.streamId;
    jsonMsg["isAsync"] = static_cast<int32_t>(memcpy.isAsync);
    return jsonMsg.dump();
}
}

namespace dynolog_npu {
namespace ipc_monitor {

MsptiMonitor::MsptiMonitor()
    : start_(false),
      subscriber_(nullptr),
      checkFlush_(false),
      flushInterval_(0) {}

MsptiMonitor::~MsptiMonitor()
{
    Uninit();
}

void MsptiMonitor::Start()
{
    if (start_.load()) {
        return;
    }
    SetThreadName("MsptiMonitor");
    if (Thread::Start() != 0) {
        LOG(ERROR) << "MsptiMonitor start failed";
        return;
    }
    start_.store(true);
    LOG(INFO) << "MsptiMonitor start successfully";
}

void MsptiMonitor::Stop()
{
    if (!start_.load()) {
        LOG(WARNING) << "MsptiMonitor is not running";
        return;
    }
    Uninit();
    if (msptiActivityFlushAll(1) != MSPTI_SUCCESS) {
        LOG(WARNING) << "MsptiMonitor stop msptiActivityFlushAll failed";
    }
    LOG(INFO) << "MsptiMonitor stop successfully";
}

void MsptiMonitor::Uninit()
{
    if (!start_.load()) {
        return;
    }
    start_.store(false);
    cv_.notify_one();
    Thread::Stop();
}

void MsptiMonitor::EnableActivity(msptiActivityKind kind)
{
    if (MSPTI_ACTIVITY_KIND_INVALID < kind && kind < MSPTI_ACTIVITY_KIND_COUNT) {
        std::lock_guard<std::mutex> lock(activityMtx_);
        if (msptiActivityEnable(kind) == MSPTI_SUCCESS) {
            enabledActivities_.insert(kind);
        } else {
            LOG(ERROR) << "MsptiMonitor enableActivity failed, kind: " << static_cast<int32_t>(kind);
        }
    }
}

void MsptiMonitor::DisableActivity(msptiActivityKind kind)
{
    if (MSPTI_ACTIVITY_KIND_INVALID < kind && kind < MSPTI_ACTIVITY_KIND_COUNT) {
        std::lock_guard<std::mutex> lock(activityMtx_);
        if (msptiActivityDisable(kind) == MSPTI_SUCCESS) {
            enabledActivities_.erase(kind);
        } else {
            LOG(ERROR) << "MsptiMonitor disableActivity failed, kind: " << static_cast<int32_t>(kind);
        }
    }
}

void MsptiMonitor::SetFlushInterval(uint32_t interval)
{
    flushInterval_.store(interval);
    checkFlush_.store(true);
    if (start_.load()) {
        cv_.notify_one();
    }
}

bool MsptiMonitor::IsStarted()
{
    return start_.load();
}

std::set<msptiActivityKind> MsptiMonitor::GetEnabledActivities()
{
    std::lock_guard<std::mutex> lock(activityMtx_);
    return enabledActivities_;
}

void MsptiMonitor::Run()
{
    if (msptiSubscribe(&subscriber_, nullptr, nullptr) != MSPTI_SUCCESS) {
        LOG(ERROR) << "MsptiMonitor run failed, msptiSubscribe failed";
        return;
    }
    if (msptiActivityRegisterCallbacks(BufferRequest, BufferComplete) != MSPTI_SUCCESS) {
        LOG(ERROR) << "MsptiMonitor run failed, msptiActivityRegisterCallbacks failed";
        return;
    }
    while (true)
    {
        std::unique_lock<std::mutex> lock(cvMtx_);
        if (flushInterval_.load() > 0) {
            cv_.wait_for(lock, std::chrono::seconds(flushInterval_.load()),
                         [&]() { return checkFlush_.load() || !start_.load();});
        } else {
            cv_.wait(lock, [&]() { return checkFlush_.load () || !start_.load();});
        }
        if (!start_.load()) {
            break;
        }
        if (checkFlush_.load()) {
            checkFlush_.store(false);
        }
        if (flushInterval_.load() > 0) {
            if (msptiActivityFlushAll(1) != MSPTI_SUCCESS) {
                LOG(ERROR) << "MsptiMonitor run msptiActivityFlushAll failed";
            }
        }
    }
    if (msptiUnsubscribe(subscriber_) != MSPTI_SUCCESS) {
        LOG(ERROR) << "MsptiMonitor run failed, msptiUnsubscribe failed";
    }
    {
        std::lock_guard<std::mutex> lock(activityMtx_);
        for (auto kind : enabledActivities_) {
            msptiActivityDisable(kind);
        }
        enabledActivities_.clear();
    }
    checkFlush_.store(false);
    flushInterval_.store(0);
}

std::atomic<uint32_t> MsptiMonitor::allocCnt{0};

void MsptiMonitor::BufferRequest(uint8_t **buffer, size_t *size, size_t *maxNumRecords)
{
    if (buffer == nullptr || size == nullptr || maxNumRecords == nullptr) {
        return;
    }
    *maxNumRecords = 0;
    if (allocCnt.load() >= MAX_ALLOC_CNT) {
        *buffer = nullptr;
        *size = 0;
        LOG(ERROR) << "MsptiMonitor BufferRequest failed, allocCnt: " << allocCnt.load();
        return;
    }
    uint8_t *pBuffer = ReinterpretConvert<uint8_t*>(MsptiMalloc(DEFAULT_BUFFER_SIZE, ALIGN_SIZE));
    if (pBuffer == nullptr) {
        *buffer = nullptr;
        *size = 0;
    } else {
        *buffer = pBuffer;
        *size = DEFAULT_BUFFER_SIZE;
        allocCnt++;
        LOG(INFO) << "MsptiMonitor BufferRequest, size: " << *size;
    }
}

void MsptiMonitor::BufferComplete(uint8_t *buffer, size_t size, size_t validSize)
{
    if (validSize > 0 && buffer != nullptr) {
        LOG(INFO) << "MsptiMonitor BufferComplete, size: " << size << ", validSize: " << validSize;
        msptiActivity *record = nullptr;
        msptiResult status = MSPTI_SUCCESS;
        do {
            status = msptiActivityGetNextRecord(buffer, validSize, &record);
            if (status == MSPTI_SUCCESS) {
                BufferConsume(record);
            } else if (status == MSPTI_ERROR_MAX_LIMIT_REACHED) {
                break;
            } else {
                LOG(ERROR) << "MsptiMonitor BufferComplete failed, status: " << static_cast<int32_t>(status);
                break;
            }
        } while (true);
        allocCnt--;
    }
    MsptiFree(buffer);
}

void MsptiMonitor::BufferConsume(msptiActivity *record)
{
    if (record == nullptr) {
        return;
    }
    std::string message;
    if (record->kind == MSPTI_ACTIVITY_KIND_MARKER) {
        msptiActivityMarker *marker = ReinterpretConvert<msptiActivityMarker*>(record);
        message = ConstructMarkerMessage(*marker);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_KERNEL) {
        msptiActivityKernel *kernel = ReinterpretConvert<msptiActivityKernel*>(record);
        message = ConstructKernelMessage(*kernel);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_HCCL) {
        msptiActivityHccl *hccl = ReinterpretConvert<msptiActivityHccl*>(record);
        message = ConstructHcclMessage(*hccl);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_API) {
        msptiActivityApi *api = ReinterpretConvert<msptiActivityApi*>(record);
        message = ConstructApiMessage(*api);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_MEMORY) {
        msptiActivityMemory *memory = ReinterpretConvert<msptiActivityMemory*>(record);
        message = ConstructMemoryMessage(*memory);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_MEMSET) {
        msptiActivityMemset *memset = ReinterpretConvert<msptiActivityMemset*>(record);
        message = ConstructMemsetMessage(*memset);
    } else if (record->kind == MSPTI_ACTIVITY_KIND_MEMCPY) {
        msptiActivityMemcpy *memcpy = ReinterpretConvert<msptiActivityMemcpy*>(record);
        message = ConstructMemcpyMessage(*memcpy);
    }
    SendMessage(message);
}

void MsptiMonitor::SendMessage(const std::string &message)
{
    if (message.empty()) {
        LOG(WARNING) << "MsptiMonitor SendMessage message is empty";
        return;
    }
    static const std::string destName = DYNO_IPC_NAME + "_data";
    static const int maxRetry = 5, retryWaitTimeUs = 1000;
    auto msg = Message::ConstructStrMessage(message, MSG_TYPE_DATA);
    if (!msg) {
        LOG(ERROR) << "MsptiMonitor ConstructStrMessage failed, message: " << message;
        return;
    }
    auto ipcClient = DynoLogNpuMonitor::GetInstance()->GetIpcClient();
    if (!ipcClient) {
        LOG(ERROR) << "DynoLogNpuMonitor ipcClient is null";
        return;
    }
    if (!ipcClient->SyncSendMessage(*msg, destName, maxRetry, retryWaitTimeUs)) {
        PLOG(ERROR) << "send mspti message failed" << message;
    }
}
} // namespace ipc_monitor
} // namespace dynolog_npu
