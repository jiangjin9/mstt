// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This source code is licensed under the MIT license found in the
// LICENSE file in the root directory of this source tree.

#pragma once

#include <memory>
#include <atomic>
#include <algorithm>
#include <vector>
#include <fstream>
#include <chrono>
#include <thread>

// Use glog for FabricManager.h
#define USE_GOOGLE_LOG

#include "dynolog/src/ipcfabric/FabricManager.h"
#include "dynolog/src/Logger.h"

namespace dynolog {
namespace tracing {
using CHAR_PTR = char *;

struct MarkerData {
    std::string name;
    uint64_t start;
    uint64_t end;
    uint64_t deviceStart;
    uint64_t deviceEnd;
    uint32_t deviceId;
    uint32_t pid;
};

class ExportLogger {
public:
    explicit ExportLogger(const std::string &path) : path_(path)
    {
      running_.store(false);
      tryNum_.store(0);
    }

    void Start()
    {
      running_.store(true);

      std::thread([this]() {
        const size_t MAX_DATA_ZISE = 30;
        const size_t MAX_TRY_NUM = 10;
        while (running_.load() && tryNum_.load() < MAX_TRY_NUM) {
          std::ofstream outFile(path_, std::ios::trunc);
          if (!outFile) {
            LOG(ERROR) << "Open export file failed, path: " << path_;
            tryNum_.fetch_add(1);
            continue;
          }
          std::vector<MarkerData> batch;
          auto starttime = std::chrono::steady_clock::now();
          {
            std::lock_guard<std::mutex> lock(mtx_);
            size_t cnt = std::min(data_.size(), MAX_DATA_ZISE);
            if (cnt > 0) {
              batch.insert(batch.end(), data_.begin(), data_.begin() + cnt);
              data_.erase(data_.begin(), data_.begin() + cnt);
            }
          }
          if (!batch.empty()) {
            for (const auto &item : batch) {
              outFile << "mct{name=\"" << item.name 
                      << "\", src=\"ht\", pid=\"" << item.pid << "\"} " 
                      << (item.end - item.start) << " " << item.start << "\n";
              outFile << "mct{name=\"" << item.name 
                      << "\", src=\"de\", did=\"" << item.deviceId << "\"} " 
                      << (item.deviceEnd - item.deviceStart) << " " << item.deviceStart << "\n";
            }
            outFile.flush();
          }
          outFile.close();
          auto endtime = std::chrono::steady_clock::now();
          auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(endtime - starttime).count();
          auto sleepTime = std::max(60000 - duration, 0L);

          if (sleepTime > 0) {
            std::this_thread::sleep_for(std::chrono::milliseconds(sleepTime));
          }
        }
      }).detach();
    }

    void Stop()
    {
      running_.store(false);
    }

    void Push(MarkerData &data)
    {
      std::lock_guard<std::mutex> lock(mtx_);
      data_.emplace_back(std::move(data));
    }

private:
    std::atomic<bool> running_;
    std::atomic<size_t> tryNum_;
    std::string path_;
    std::mutex mtx_;
    std::vector<MarkerData> data_;
};

class IPCMonitor {
public:
    using FabricManager = dynolog::ipcfabric::FabricManager;
    IPCMonitor(const std::string& ipc_fabric_name = "dynolog");
    virtual ~IPCMonitor();

    void loop();
    void dataLoop();

    void release();

    bool CreateExportPath(const std::string &path);

public:
    virtual void processMsg(std::unique_ptr<ipcfabric::Message> msg);
    virtual void processDataMsg(std::unique_ptr<ipcfabric::Message> msg);
    void getLibkinetoOnDemandRequest(std::unique_ptr<ipcfabric::Message> msg);
    void registerLibkinetoContext(std::unique_ptr<ipcfabric::Message> msg);
    void updateLibkinetoStatus(std::unique_ptr<ipcfabric::Message> msg, const std::string& msgType);
    void updateLibkinetoRank0Status(std::unique_ptr<ipcfabric::Message> msg);
    void setLogger(std::unique_ptr<Logger> logger);
    void LogData(const nlohmann::json& result);

    std::unique_ptr<ipcfabric::FabricManager> ipc_manager_;
    std::unique_ptr<ipcfabric::FabricManager> data_ipc_manager_;
    std::unique_ptr<Logger> logger_;

    std::unique_ptr<ExportLogger> loggerGenerator_;

  // friend class test_case_name##_##test_name##_Test
    friend class IPCMonitorTest_LibkinetoRegisterAndOndemandTest_Test;
private:
    std::string exportPath_;
private:
    static std::string DirName(const std::string &path);
    static bool IsFileExist(const std::string &path);
    static bool IsDir(const std::string &path);
    static bool CreateDir(const std::string &path);
};

} // namespace tracing
} // namespace dynolog
