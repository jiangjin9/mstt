#include <cstring>
#include <thread>

#include "utils/FileUtils.hpp"
#include "utils/DataTransform.hpp"
#include "utils/MathUtils.hpp"
#include "core/AclTensor.hpp"
#include "base/ErrorInfos.hpp"
#include "ThirdParty/ACL/AclApi.hpp"
#include "ThirdParty/ACL/AclDumpData.pb.h"
#include "AclDumpDataProcessor.hpp"

namespace MindStudioDebugger {

constexpr size_t headerOffset = sizeof(uint64_t);
constexpr size_t kDhaAtomicAddInfoSize = 128;
constexpr size_t kL2AtomicAddInfoSize = 128;
constexpr size_t kAiCoreInfoSize = 256;
constexpr size_t kDhaAtomicAddStatusSize = 256;
constexpr size_t kL2AtomicAddStatusSize = 256;
constexpr size_t kUint64Size = sizeof(uint64_t);
constexpr char* debugFileSign = "Opdebug.Node_OpDebug.";

AclDumpDataProcessor::~AclDumpDataProcessor()
{
    while (!buffer.empty()) {
        delete buffer.front();
        buffer.pop();
    }
}

std::string AclDumpDataProcessor::ToString()
{

}

DebuggerErrno AclDumpDataProcessor::PushData(const acldumpChunk *chunk)
{
    if (completed) {
        return DebuggerErrno::ERROR_INVALID_OPERATE;
    }

    size_t len = chunk->bufLen;
    /* 防止正负翻转 */
    if (SIZE_MAX - len < totalLen || totalLen + len > kMaxDataLen || len == 0) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_BUFFER_OVERFLOW,
                                        "Acl dump data processor(" +  dumpPath + "): buffer overflow(cached size " +
                                        std::to_string(totalLen) + ", receiving size " + std::to_string(len) + ").");
        return DebuggerErrno::ERROR_BUFFER_OVERFLOW;
    }

    std::vector<uint8_t> *p = new std::vector<uint8_t>(len);
    if (p == nullptr) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_NO_MEMORY,
                                        "Acl dump data processor(" +  dumpPath + "): Alloc failed(" +
                                        std::to_string(len) + " bytes).");
        return DebuggerErrno::ERROR_NO_MEMORY;
    }

    if (memcpy_s(p->data(), len, chunk->dataBuf, len) != 0) {
        delete p;
        return DebuggerErrno::ERROR_SYSCALL_FAILED;
    }

    buffer.push(p);
    totalLen += len;
    if (!chunk->isLastChunk) {
        return DebuggerErrno::OK;
    }

    DebuggerErrno ret = ConcatenateData();
    if (ret != DebuggerErrno::OK) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, ret,
                                        "Acl dump data processor(" +  dumpPath + "): Failed to concatenate data.");
        return ret;
    }

    completed = true;
    return DebuggerErrno::OK;
}

DebuggerErrno AclDumpDataProcessor::ConcatenateData()
{
    if (!completed) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_INVALID_OPERATE,
                                        "Acl dump data processor(" +  dumpPath + "): Data is incomplete.");
        return DebuggerErrno::ERROR_INVALID_OPERATE;
    }

    /* 为了减少数据重复拷贝，此处只整合一次，不再剥数据头，用偏移来取数据段 */
    std::vector<uint8_t> *p = new std::vector<uint8_t>(totalLen);
    if (p == nullptr) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_NO_MEMORY,
                                        "Acl dump data processor(" +  dumpPath + "): Alloc failed(" +
                                        std::to_string(totalLen) + " bytes).");
        return DebuggerErrno::ERROR_NO_MEMORY;
    }

    size_t offset = 0;
    uint8_t* msg = p->data();
    while (!buffer.empty()) {
        if (memcpy_s(msg + offset, totalLen - offset, buffer.front()->data(), buffer.front()->size()) != 0) {
            delete p;
            ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_SYSCALL_FAILED,
                                            "Acl dump data processor(" +  dumpPath + "): Failed to copy data.");
            return DebuggerErrno::ERROR_SYSCALL_FAILED;
        }
        offset += buffer.front()->size();
        delete buffer.front();
        buffer.pop();
    }
    buffer.push(p);

    if (totalLen < sizeof(uint64_t)) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_INVALID_FORMAT,
                                        "Acl dump data processor(" +  dumpPath + "): Invalid data length " +
                                        std::to_string(totalLen) + ".");
        return DebuggerErrno::ERROR_INVALID_FORMAT;
    }

    uint64_t headerLen = *(reinterpret_cast<const uint64_t *>(msg));
    if (totalLen < headerOffset + headerLen) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_INVALID_FORMAT,
                                        "Acl dump data processor(" +  dumpPath + "): Invalid eader len " +
                                        std::to_string(headerLen) + "/" + std::to_string(totalLen) + ".");
        return DebuggerErrno::ERROR_INVALID_FORMAT;
    }

    dataOffset = headerOffset + headerLen;
    return DebuggerErrno::OK;
}

static nlohmann::json ParseOverflowInfo(const uint8_t* data) {
    uint32_t index = 0;
    nlohmann::json overflowInfo;
    uint64_t modelId = DataTransform::UnpackUint64Value_Le(data);
    index += kUint64Size;
    uint64_t streamId = DataTransform::UnpackUint64Value_Le(data + index);
    index += kUint64Size;
    uint64_t taskId = DataTransform::UnpackUint64Value_Le(data + index);
    index += kUint64Size;
    uint64_t taskType = DataTransform::UnpackUint64Value_Le(data + index);
    index += kUint64Size;
    uint64_t pcStart = DataTransform::UnpackUint64Value_Le(data + index);
    index += kUint64Size;
    uint64_t paraBase = DataTransform::UnpackUint64Value_Le(data + index);

    overflowInfo["model_id"] = modelId;
    overflowInfo["stream_id"] = streamId;
    overflowInfo["task_id"] = taskId;
    overflowInfo["task_type"] = taskType;
    overflowInfo["pc_start"] = DataTransform::U64ToHexString(pcStart);
    overflowInfo["para_base"] = DataTransform::U64ToHexString(paraBase);
    return std::move(overflowInfo);
}

static DebuggerErrno DumpOpDebugDataToDisk(const std::string& dumpPath, AclDumpData::DumpData& dumpData,
                                           const uint8_t* data)
{
  std::string outPath = dumpPath + ".output.";
  uint32_t num = dumpData.output().size();
  for (uint32_t slot = 0; slot < num; slot++) {
    uint32_t offset = 0;
    // parse DHA Atomic Add info
    nlohmann::json dhaAtomicAddInfo = ParseOverflowInfo(data + offset);
    offset += kDhaAtomicAddInfoSize;
    // parse L2 Atomic Add info
    nlohmann::json l2AtomicAddInfo = ParseOverflowInfo(data + offset);
    offset += kL2AtomicAddInfoSize;
    // parse AICore info
    nlohmann::json aiCoreInfo = ParseOverflowInfo(data + offset);
    offset += kAiCoreInfoSize;
    // parse DHA Atomic Add status
    dhaAtomicAddInfo["status"] = DataTransform::UnpackUint64Value_Le(data + offset);
    offset += kDhaAtomicAddStatusSize;
    // parse L2 Atomic Add status
    l2AtomicAddInfo["status"] = DataTransform::UnpackUint64Value_Le(data + offset);
    offset += kL2AtomicAddStatusSize;
    // parse AICore status
    uint64_t kernelCode = DataTransform::UnpackUint64Value_Le(data + offset);
    offset += kUint64Size;
    uint64_t blockIdx = DataTransform::UnpackUint64Value_Le(data + offset);
    offset += kUint64Size;
    uint64_t status = DataTransform::UnpackUint64Value_Le(data + offset);
    aiCoreInfo["kernel_code"] = DataTransform::U64ToHexString(kernelCode);
    aiCoreInfo["block_idx"] = blockIdx;
    aiCoreInfo["status"] = status;

    nlohmann::json opdebugData;
    opdebugData["DHA Atomic Add"] = dhaAtomicAddInfo;
    opdebugData["L2 Atomic Add"] = l2AtomicAddInfo;
    opdebugData["AI Core"] = aiCoreInfo;

    // save json to file
    DebuggerErrno ret = FileUtils::DumpJson(outPath + std::to_string(slot) + ".json", opdebugData);
    if (ret != DebuggerErrno::OK) {
        return ret;
    }
  }
  return DebuggerErrno::OK;
}

static DebuggerErrno ConvertFormatDeviceToHost(AclTensorInfo& tensor)
{
    if (tensor.deviceFmt == tensor.hostFmt) {
        return DebuggerErrno::OK;
    }

    TensorTransFunc func = AclTensor::GetTensorTransFunc(tensor.deviceFmt, tensor.hostFmt);
    if (func == nullptr || AclTensor::SizeOfTensor(tensor) == 0) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_INFO, DebuggerErrno::OK,
                                        "Do not support convert format from " + std::to_string(tensor.deviceFmt) + 
                                        " to " + std::to_string(tensor.hostFmt) + ".");
        return DebuggerErrno::OK;
    }

    return func(tensor);
}

static DebuggerErrno DumpOneAclTensor(AclTensorInfo& tensor)
{
    /* TODO */
    return DebuggerErrno::OK;
}

static void DumpAclTensor(std::vector<AclTensorInfo>::iterator begin,
                          std::vector<AclTensorInfo>::iterator end)
{
    DebuggerErrno ret = DebuggerErrno::OK;
    for (auto it = begin; it != end; it++) {
        ret = DumpOneAclTensor(*it);
        if (ret != DebuggerErrno::OK) {
            ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_WARNING, ret, it->ToString() + ": Failed to dump to disk.");
            break;
        }
    }
    return;
}

static DebuggerErrno DumpTensorDataToDisk(const std::string& dumpPath, AclDumpData::DumpData& dumpData,
                                          const uint8_t* data)
{
    std::vector<AclTensorInfo> aclTensorInfos;
    uint64_t offset = 0;
    uint32_t slot = 0;
    for (auto& tensor : dumpData.input()) {
        aclTensorInfos.push_back(AclTensor::ParseAttrsFromDumpData(dumpPath, data + offset, tensor, "input", slot));
        offset += tensor.size();
        slot++;
    }

    slot = 0;
    for (auto& tensor : dumpData.output()) {
        aclTensorInfos.push_back(AclTensor::ParseAttrsFromDumpData(dumpPath, data + offset, tensor, "output", slot));
        offset += tensor.size();
        slot++;
    }

    if (aclTensorInfos.empty()) {
        return DebuggerErrno::OK;
    }

    /* 根据tensor的数据量，1MB以下串行，1MB以上多线程并发，最大并发量为 最大线程数/4 */
    constexpr int kMaxTensorSize = 1024 * 1024;
    if (offset < kMaxTensorSize) {
        DumpAclTensor(aclTensorInfos.begin(), aclTensorInfos.end());
    } else {
        size_t concurrent = std::max<size_t>(1, std::thread::hardware_concurrency() / 4);
        concurrent = std::min(concurrent, aclTensorInfos.size());
        size_t total = aclTensorInfos.size();
        size_t batch = MathUtils::DivCeil(total, concurrent);
        size_t cur = 0;
        std::vector<std::thread> threads;
        std::vector<AclTensorInfo>::iterator begin = aclTensorInfos.begin();

        threads.reserve(concurrent);
        while (cur < total) {
            threads.emplace_back(std::thread(&DumpAclTensor, begin + cur, begin + std::min(total, cur + batch)));
            cur += batch;
        }

        for (auto& t : threads) {
            if (t.joinable()) {
                t.join();
            }
        }
    }

    DebuggerErrLevel err = ErrorInfosManager::GetTopErrLevelInDuration();
    if (err >= DebuggerErrLevel::LEVEL_ERROR) {
        return DebuggerErrno::ERROR;
    }

    return DebuggerErrno::OK;
}

static DebuggerErrno DumpStatsDataToDisk(const std::string& dumpPath, AclDumpData::DumpData& dumpData,
                                         const uint8_t* data)
{
    /* TODO */
}

DebuggerErrno AclDumpDataProcessor::DumpToDisk()
{
    if (!completed) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_INVALID_OPERATE,
                                        "Acl dump data processor(" +  dumpPath + "): Data is incomplete.");
        return DebuggerErrno::ERROR_INVALID_OPERATE;
    }

    uint8_t* msg = buffer.front()->data();
    AclDumpData::DumpData dumpData;
    if (!dumpData.ParseFromArray(msg + headerOffset, dataOffset - headerOffset)) {
        ErrorInfosManager::LogErrorInfo(DebuggerErrLevel::LEVEL_ERROR, DebuggerErrno::ERROR_INVALID_FORMAT,
                                        "Acl dump data processor(" +  dumpPath + "): Failed to parse header.");
        return DebuggerErrno::ERROR_INVALID_FORMAT;
    }

    DebuggerErrno ret;
    if (FileUtils::GetFileName(dumpPath).find(debugFileSign) == 0 &&
        DebuggerConfig::GetInstance().GetOverflowCheckCfg() != nullptr) {
        ret = DumpOpDebugDataToDisk(dumpPath, dumpData, msg + dataOffset);
    } else if (DebuggerConfig::GetInstance().GetStatisticsCfg() != nullptr &&
               hostAnalysisOpts.empty()) {
        ret = DumpStatsDataToDisk(dumpPath, dumpData, msg + dataOffset);
    } else {
        ret = DumpTensorDataToDisk(dumpPath, dumpData, msg + dataOffset);
    }
}

}
