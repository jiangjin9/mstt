// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This source code is licensed under the MIT license found in the
// LICENSE file in the root directory of this source tree.

#include "dynolog/src/tracing/IPCMonitor.h"
#include <glog/logging.h>
#include <nlohmann/json.hpp>
#include <cstring>
#include <unistd.h>
#include <cstdint>
#include <ostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include <fcntl.h>
#include <libgen.h>
#include <climits>
#include <sys/types.h>
#include <sys/stat.h>
#include "dynolog/src/LibkinetoConfigManager.h"
#include "dynolog/src/ipcfabric/Utils.h"

namespace dynolog {
namespace tracing {

constexpr int kSleepUs = 10000;
constexpr int kDataMsgSleepUs = 1000;
const std::string kLibkinetoRequest = "req";
const std::string kLibkinetoContext = "ctxt";
const std::string kLibkinetoData = "data";
const mode_t DATA_FILE_AUTHORITY = 0640;
const mode_t DATA_DIR_AUTHORITY = 0750;
const uint64_t ns_to_ms = 1000000;

IPCMonitor::IPCMonitor(const std::string& ipc_fabric_name)
{
    ipc_manager_ = FabricManager::factory(ipc_fabric_name);
    data_ipc_manager_ = FabricManager::factory(ipc_fabric_name + "_data");
    // below ensures singleton exists
    LOG(INFO) << "Kineto config manager : active processes = "
        << LibkinetoConfigManager::getInstance()->processCount("0");
}

IPCMonitor::~IPCMonitor()
{
    if (loggerGenerator_) {
        loggerGenerator_->Stop();
    }
}

std::string IPCMonitor::DirName(const std::string &path)
{
    std::string tmpPath = std::string(path.begin(), path.end());
    CHAR_PTR cPath = dirname(const_cast<CHAR_PTR>(tmpPath.data()));
    return cPath ? std::string(cPath) : "";
}

bool IPCMonitor::IsFileExist(const std::string &path)
{
    return access(path.c_str(), F_OK) == 0;
}

bool IPCMonitor::IsDir(const std::string &path)
{
    struct stat st{};
    int ret = stat(path.c_str(), &st);
    if (ret != 0) {
        return false;
    }
    return S_ISDIR(st.st_mode);
}

bool IPCMonitor::CreateDir(const std::string &path)
{
    if (IsFileExist(path)) {
        return IsDir(path);
    }
    size_t pos = 0;
    while ((pos = path.find_first_of('/', pos)) != std::string::npos) {
        std::string subPath = path.substr(0, pos++);
        if (IsFileExist(subPath)) {
            if (IsDir(subPath)) {
                continue;
            } else {
                return false;
            }
        }
        if (mkdir(subPath.c_str(), DATA_DIR_AUTHORITY) != 0) {
            if (errno != EEXIST) {
                return false;
            }
        }
    }
    auto ret = mkdir(path.c_str(), DATA_DIR_AUTHORITY);
    return (ret == 0 || errno == EEXIST);
}

bool IPCMonitor::CreateExportPath(const std::string &path)
{
    if (path.empty() || path.size() >= PATH_MAX) {
        LOG(ERROR) << "Export path to save data is invalid! Please input a valid path.";
        return false;
    }
    if (!CreateDir(DirName(path))) {
        LOG(ERROR) << "Create dir failed, path: " << DirName(path);
        return false;
    }
    int fd = open(path.c_str(), O_CREAT | O_WRONLY | O_TRUNC, DATA_FILE_AUTHORITY);
    if (fd < 0 || close(fd) != 0) {
        LOG(ERROR) << "Create file failed, path: " << path << ", errno: " << errno;
        return false;
    }
    LOG(INFO) << "Create export path successfully, path: " << path;
    exportPath_ = path;
    loggerGenerator_ = std::make_unique<ExportLogger>(exportPath_);
    loggerGenerator_->Start();
    return true;
}

void IPCMonitor::release()
{
    LOG(INFO) << "Start to release IPCMonitor!";
    if (ipc_manager_) {
        ipc_manager_.reset();
    }

    if (data_ipc_manager_) {
        data_ipc_manager_.reset();
    }

    if (logger_) {
        logger_.reset();
    }
}

void IPCMonitor::loop()
{
    while (ipc_manager_) {
        if (ipc_manager_->recv()) {
            std::unique_ptr<ipcfabric::Message> msg = ipc_manager_->retrieve_msg();
            processMsg(std::move(msg));
        }
        /* sleep override */
        usleep(kSleepUs);
    }
}

void IPCMonitor::dataLoop()
{
    while (data_ipc_manager_) {
        if (data_ipc_manager_->recv()) {
            std::unique_ptr<ipcfabric::Message> msg = data_ipc_manager_->retrieve_msg();
            processDataMsg(std::move(msg));
        }
        /* sleep override */
        usleep(kDataMsgSleepUs);
    }
}

void IPCMonitor::processMsg(std::unique_ptr<ipcfabric::Message> msg)
{
    if (!ipc_manager_) {
        LOG(ERROR) << "Fabric Manager not initialized";
        return;
    }
    // sizeof(msg->metadata.type) = 32, well above the size of the constant
    // strings we are comparing against. memcmp is safe
    if (memcmp( // NOLINT(facebook-security-vulnerable-memcmp)
        msg->metadata.type,
        kLibkinetoContext.data(),
        kLibkinetoContext.size()) == 0) {
        registerLibkinetoContext(std::move(msg));
    } else if (
        memcmp( // NOLINT(facebook-security-vulnerable-memcmp)
            msg->metadata.type,
            kLibkinetoRequest.data(),
            kLibkinetoRequest.size()) == 0) {
        getLibkinetoOnDemandRequest(std::move(msg));
    } else if (
        memcmp( // NOLINT(facebook-security-vulnerable-memcmp)
            msg->metadata.type,
            kLibkinetoTraceStatus.data(),
            kLibkinetoTraceStatus.size()) == 0) {
        updateLibkinetoStatus(std::move(msg), kLibkinetoTraceStatus);
    } else if (
        memcmp( // NOLINT(facebook-security-vulnerable-memcmp)
            msg->metadata.type,
            kLibkinetoMonitorStatus.data(),
            kLibkinetoMonitorStatus.size()) == 0) {
        updateLibkinetoStatus(std::move(msg), kLibkinetoMonitorStatus);
    } else if (
        memcmp(
            msg->metadata.type,
            kLibkinetoRankStatus.data(),
            kLibkinetoRankStatus.size()) == 0) {
        updateLibkinetoRank0Status(std::move(msg));
    } else {
        LOG(ERROR) << "TYPE UNKOWN: " << msg->metadata.type;
    }
}

void tracing::IPCMonitor::setLogger(std::unique_ptr<Logger> logger)
{
    logger_ = std::move(logger);
}

void IPCMonitor::LogData(const nlohmann::json& result)
{
    if (!exportPath_.empty()) {
        struct MarkerData data;
        data.name = result["name"].get<std::string>();
        data.pid = result["pid"].get<uint32_t>();
        data.deviceId = result["did"].get<uint32_t>();
        data.start = result["hst"].get<uint64_t>() / ns_to_ms;
        data.end = result["hed"].get<uint64_t>() / ns_to_ms;
        data.deviceStart = result["dst"].get<uint64_t>() / ns_to_ms;
        data.deviceEnd = result["ded"].get<uint64_t>() / ns_to_ms;
        loggerGenerator_->Push(data);
    } else {
        auto timestamp = result["timestamp"].get<uint64_t>();
        logger_->logUint("timestamp", timestamp);
        auto duration = result["duration"].get<uint64_t>();
        logger_->logUint("duration", duration);
        auto deviceId = result["deviceId"].get<std::uint64_t>();
        logger_->logUint("deviceId", deviceId);
        auto name = result["name"].get<std::string>();
        logger_->logStr("name", name);
        auto sourceKind = result["sourceKind"].get<std::string>();
        logger_->logStr("sourceKind", sourceKind);
        logger_->finalize();
    }
}

void IPCMonitor::processDataMsg(std::unique_ptr<ipcfabric::Message> msg)
{
    if (!data_ipc_manager_) {
        LOG(ERROR) << "Fabric Manager not initialized";
        return;
    }
    if (memcmp( // NOLINT(facebook-security-vulnerable-memcmp)
        msg->metadata.type,
        kLibkinetoData.data(),
        kLibkinetoData.size()) == 0) {
        std::string message = std::string((char*)msg->buf.get(), msg->metadata.size);
        try {
            nlohmann::json result = nlohmann::json::parse(message);
            LOG(INFO) << "Received data message : " << result;
            LogData(result);
        } catch (nlohmann::json::parse_error&) {
        LOG(ERROR) << "Error parsing message = " << message;
        return;
        }
    } else {
        LOG(ERROR) << "TYPE UNKOWN: " << msg->metadata.type;
    }
}

void IPCMonitor::getLibkinetoOnDemandRequest(
    std::unique_ptr<ipcfabric::Message> msg)
{
    if (!ipc_manager_) {
        LOG(ERROR) << "Fabric Manager not initialized";
        return;
    }
    std::string ret_config = "";
    ipcfabric::LibkinetoRequest* req =
        (ipcfabric::LibkinetoRequest*)msg->buf.get();
    if (req->n == 0) {
        LOG(ERROR) << "Missing pids parameter for type " << req->type;
        return;
    }
    std::vector<int32_t> pids(req->pids, req->pids + req->n);
    try {
        ret_config = LibkinetoConfigManager::getInstance()->obtainOnDemandConfig(
            std::to_string(req->jobid), pids, req->type);
    } catch (const std::runtime_error& ex) {
        LOG(ERROR) << "Kineto config manager exception : " << ex.what();
    }
    std::unique_ptr<ipcfabric::Message> ret =
        ipcfabric::Message::constructMessage<decltype(ret_config)>(
            ret_config, kLibkinetoRequest);
    if (!ipc_manager_->sync_send(*ret, msg->src)) {
        LOG(ERROR) << "Failed to return config to libkineto: IPC sync_send fail";
    }
    return;
}

void IPCMonitor::registerLibkinetoContext(
    std::unique_ptr<ipcfabric::Message> msg)
{
    if (!ipc_manager_) {
        LOG(ERROR) << "Fabric Manager not initialized";
        return;
    }
    ipcfabric::LibkinetoContext* ctxt =
        (ipcfabric::LibkinetoContext*)msg->buf.get();
    int32_t size = -1;
    try {
        size = LibkinetoConfigManager::getInstance()->registerLibkinetoContext(
            std::to_string(ctxt->jobid), ctxt->pid, ctxt->gpu);
    } catch (const std::runtime_error& ex) {
    LOG(ERROR) << "Kineto config manager exception : " << ex.what();
    }
    std::unique_ptr<ipcfabric::Message> ret =
        ipcfabric::Message::constructMessage<decltype(size)>(
            size, kLibkinetoContext);
    if (!ipc_manager_->sync_send(*ret, msg->src)) {
        LOG(ERROR) << "Failed to send ctxt from dyno: IPC sync_send fail";
    }
    return;
}

void IPCMonitor::updateLibkinetoStatus(
    std::unique_ptr<ipcfabric::Message> msg, const std::string& msgType)
{
    struct NpuStatus {
        int32_t status;
        pid_t pid;
        int64_t jobId;
    };
    NpuStatus* status = (NpuStatus*)msg->buf.get();
    try {
        LibkinetoConfigManager::getInstance()->updateNpuStatus(
            std::to_string(status->jobId), status->pid, status->status, msgType);
    } catch (const std::runtime_error& ex) {
    LOG(ERROR) << "Kineto config manager exception when updateNpuStatus: " << ex.what();
    }
}

void IPCMonitor::updateLibkinetoRank0Status(std::unique_ptr<ipcfabric::Message> msg)
{
    struct NpuRankStatus {
        int32_t rankId;
        pid_t pid;
        int64_t jobId;
    };
    NpuRankStatus* status = (NpuRankStatus*)msg->buf.get();
    log(INFO) << "jobId: " << status->jobId << ", pid: " << status->pid << ", rankId: " << status->rankId;
    try {
        LibkinetoConfigManager::getInstance()->updateNpuRank0Status(
            std::to_string(status->jobId), status->pid, status->rankId);
    } catch (const std::runtime_error& ex) {
    LOG(ERROR) << "Kineto config manager exception when updateNpuRank0Status: " << ex.what();
    }
}

} // namespace tracing
} // namespace dynolog
