#ifndef METRIC_PROCESS_BASE_H
#define METRIC_PROCESS_BASE_H

#include <nlohmann/json.hpp>

#include "DynoLogNpuMonitor.h"
#include "NpuIpcClient.h"
#include "mspti.h"

namespace dynolog_npu {
namespace ipc_monitor {
namespace metric {
class MetricProcessBase
{
public:
    void SendMessage(std::string message)
    {
        if (message.empty()) {
            std::cout << "MsptiMonitor::SendMessage message is empty" << std::endl;
            return;
        }
        static const std::string destName = DYNO_IPC_NAME + "_data";
        static const int maxRetry = 5, retryWaitTimeUs = 1000;
        auto msg = Message::ConstructStrMessage(message, MSG_TYPE_DATA);
        if (!msg) {
            std::cout << "MsptiMonitor::ConstructStrMessage failed, message: " << message << std::endl;
            return;
        }
        auto ipcClient = DynoLogNpuMonitor::GetInstance()->GetIpcClient();
        if (!ipcClient) {
            std::cout << "DynoLogNpuMonitor ipcClient is nullptr" << std::endl;
            return;
        }
        if (!ipcClient->SyncSendMessage(*msg, destName, maxRetry, retryWaitTimeUs)) {
            std::cout << "send mspti message failed: " << message << std::endl;
            perror("send mspti message failed");
        }
    }

    virtual void ConsumeMsptiData(msptiActivity *record) = 0;
    virtual std::string AggregatedData() = 0;
    virtual void Clear() = 0;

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
};
}
}
}
#endif