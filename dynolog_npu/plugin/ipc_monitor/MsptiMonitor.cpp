#include "MsptiMonitor.h"

#include <unistd.h>
#include <unordered_map>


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
    std::ostringstream oss;
    oss << "[Marker]name: " << marker.name << ", flag: " << marker.flag << ", sourceKind: " << marker.sourceKind
        << ", timestamp: " << marker.timestamp << ", id: " << marker.id << ", objectId: " << marker.objectId.pt.processId
        << ", " << marker.objectId.pt.threadId;
    return oss.str();
}

std::string ConstructKernelMessage(const msptiActivityKernel& kernel)
{
    std::ostringstream oss;
    oss << "[Kernel]name: " << kernel.name << ", type: " << kernel.type << ", start: " << kernel.start << ", end: "
        << kernel.end << ", deviceId: " << kernel.ds.deviceId << ", streamId " << kernel.ds.streamId;
    return oss.str();
}

std::string ConstructHcclMessage(const msptiActivityHccl& hccl)
{
    std::ostringstream oss;
    oss << "[Hccl]name: " << hccl.name << ", commName: " << hccl.commName << ", start: " << hccl.start << ", end: "
        << hccl.end << ", bandWidth: " << hccl.bandWidth << ", deviceId: " << hccl.ds.deviceId << ", streamId " << hccl.ds.streamId;
    return oss.str();
}

std::string ConstructApiMessage(const msptiActivityApi& api)
{
    std::ostringstream oss;
    oss << "[Api]name: " << api.name << ", start: " << api.start << ", end: " << api.end << ", processId: "
        << api.pt.processId << ", threadId: " << api.pt.threadId;
    return oss.str();
}

std::string ConstructMemoryMessage(const msptiActivityMemory& memory)
{
    std::ostringstream oss;
    oss << "[Memory]optype: " << (memory.memoryOperationType == MSPTI_ACTIVITY_MEMORY_OPERATION_TYPE_ALLOCATATION ? "alloc" : "free")
        << ", kind: " << static_cast<int32_t>(memory.memoryKind) << ", start: " << memory.start << ", end: " << memory.end
        << ", address: " << memory.address << ", bytes: " << memory.bytes << ", processId: " << memory.processId
        << ", deviceId: " << memory.deviceId << ", streamId " << memory.streamId;
    return oss.str();
}

std::string ConstructMemsetMessage(const msptiActivityMemset& memset)
{
    std::ostringstream oss;
    oss << "[Memset]value: " << memset.value << ", bytes: " << memset.bytes << ", start: " << memset.start << ", end: " << memset.end
        << ", deviceId: " << memset.deviceId << ", streamId " << memset.streamId << ", isAsync: " << memset.isAsync;
    return oss.str();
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
    std::ostringstream oss;
    oss << "[Memcpy]kind: " << memcpyKind << ", bytes: " << memcpy.bytes << ", start: " << memcpy.start << ", end: " << memcpy.end
        << ", deviceId: " << memcpy.deviceId << ", streamId " << memcpy.streamId << ", isAsync: " << memcpy.isAsync;
    return oss.str();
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
        std::cout << "MsptiMonitor::Start failed" << std::endl;
        return;
    }
    start_.store(true);
}

void MsptiMonitor::Stop()
{
    if (!start_.load()) {
        return;
    }
    Uninit();
    if (msptiActivityFlushAll(1) != MSPTI_SUCCESS) {
        std::cout << "MsptiMonitor::Stop msptiActivityFlushAll failed" << std::endl;
    }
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
            std::cout << "MsptiMonitor::EnableActivity failed, kind: " << static_cast<int32_t>(kind) << std::endl;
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
            std::cout << "MsptiMonitor::DisableActivity failed, kind: " << static_cast<int32_t>(kind) << std::endl;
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

void MsptiMonitor::Run()
{
    if (msptiSubscribe(&subscriber_, nullptr, nullptr) != MSPTI_SUCCESS) {
        std::cout << "MsptiMonitor::Run failed, msptiSubscribe failed" << std::endl;
        return;
    }
    if (msptiActivityRegisterCallbacks(BufferRequest, BufferComplete) != MSPTI_SUCCESS) {
        std::cout << "MsptiMonitor::Run failed, msptiActivityRegisterCallbacks failed" << std::endl;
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
                std::cout << "MsptiMonitor::Run msptiActivityFlushAll failed" << std::endl;
            }
        }
    }
    if (msptiUnsubscribe(subscriber_) != MSPTI_SUCCESS) {
        std::cout << "MsptiMonitor::Run failed, msptiUnsubscribe failed" << std::endl;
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
NpuIpcEndPoint<0> MsptiMonitor::ipcEndPoint{"DynoMsptiMonitor" + GenerateUuidV4()};

void MsptiMonitor::BufferRequest(uint8_t **buffer, size_t *size, size_t *maxNumRecords)
{
    if (buffer == nullptr || size == nullptr || maxNumRecords == nullptr) {
        return;
    }
    *maxNumRecords = 0;
    if (allocCnt.load() >= MAX_ALLOC_CNT) {
        *buffer = nullptr;
        *size = 0;
        std::cout << "MsptiMonitor::BufferRequest failed, allocCnt: " << allocCnt.load() << std::endl;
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
    }
}

void MsptiMonitor::BufferComplete(uint8_t *buffer, size_t size, size_t validSize)
{
    if (validSize > 0 && buffer != nullptr) {
        msptiActivity *record = nullptr;
        msptiResult status = MSPTI_SUCCESS;
        do {
            status = msptiActivityGetNextRecord(buffer, validSize, &record);
            if (status == MSPTI_SUCCESS) {
                BufferConsume(record);
            } else if (status == MSPTI_ERROR_MAX_LIMIT_REACHED) {
                break;
            } else {
                std::cout << "MsptiMonitor::BufferComplete failed, status: " << static_cast<int32_t>(status) << std::endl;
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
        return;
    }
    static const std::string destName = "DynoMsptiData";
    static const int maxRetry = 5;
    int i = 0, retryWaitTimeUs = 1000;
    std::vector<NpuPayLoad> payloads{NpuPayLoad(message.size() + 1, const_cast<char*>(message.c_str()))};
    try {
        auto ctxt = ipcEndPoint.BuildSendNpuCtxt(destName, payloads, std::vector<int>());
        while (!ipcEndPoint.TrySendMessage(*ctxt) && i < maxRetry) {
            i++;
            usleep(retryWaitTimeUs);
            retryWaitTimeUs <<= 1;
        }
    } catch (const std::exception &e) {
        std::cout << "send mspti message failed: " << e.what() << std::endl;
    }
    if (i >= maxRetry) {
        std::cout << "send mspti message failed: " << message << std::endl;
        perror("send mspti message failed");
    }
}
} // namespace ipc_monitor
} // namespace dynolog_npu
