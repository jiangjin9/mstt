// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This src code is licensed under the MIT license found in the
// LICENSE file in the root directory of this src tree.

#pragma once

#include <memory>
#include <fstream>
#include <string>
#include <chrono>
#include <thread>
#include <atomic>
#include <mutex>
#include <iostream>

// Use glog for FabricManager.h
#define USE_GOOGLE_LOG

#include "dynolog/src/ipcfabric/FabricManager.h"
#include "dynolog/src/Logger.h"

namespace dynolog {
namespace tracing {

class LoggerGenerator {
public:
    LoggerGenerator(const std::string& exportFilePath,
                    const int &logcnt) : logFilePath_(exportFilePath), running_(false), logCnt_(logcnt) {}

    void start() {
      running_ = true;
      std::thread([this]() {
        int cnt = 0;
        while (running_) {
          auto starttime = std::chrono::steady_clock::now();
          {
            std::lock_guard<std::mutex> lock(mutex_);
            std::ofstream logFile(logFilePath_, std::ios::trunc);
            if (!logFile) {
              std::cerr << "Failed to open log file: " << logFilePath_ << std::endl;
              continue;
            }
            generateLog(logFile, cnt);
          }
          auto endtime = std::chrono::steady_clock::now();
          auto eplashedMs = std::chrono::duration_cast<std::chrono::milliseconds>(endtime - starttime).count();
          auto sleepTime = intervalMs_ - eplashedMs;

          if (sleepTime > 0) {
            std::this_thread::sleep_for(std::chrono::milliseconds(sleepTime));
          }
          cnt++;
        }
      }).detach();
    }

    void stop() {
      running_ = false;
    }
private:
    std::atomic<bool> running_;
    std::mutex mutex_;
    std::string logFilePath_;
    int logCnt_;
    const int intervalMs_ = 60000; // 1 minute

    inline int GetDuration(int step) {
      int duration = 0;
      int ret = step % 20;
      switch (ret) {
        case 1:
        case 2:
        case 3:
        case 4:
        case 5:
          duration = 1000;
          break;
        case 6:
          duration = 1500;
          break;
        case 7:
          duration = 2000;
          break;
        case 8:
          duration = 2500;
          break;
        case 9:
          duration = 3000;
          break;
        case 10:
          duration = 3500;
          break;
        case 11:
        case 12:
        case 13:
        case 14:
        case 15:
          duration = 4000;
          break;
        case 16:
          duration = 3500;
          break;
        case 17:
          duration = 3000;
          break;
        case 18:
          duration = 2500;
          break;
        case 19:
          duration = 2000;
          break;
        case 0:
          duration = 1500;
          break;
      }
      return duration;
    }

    void generateLog(std::ofstream& logFile, const int cnt) {
      int start = 1 + cnt * logCnt_;
      int end = logCnt_ + cnt * logCnt_;
      int64_t timestamp = std::chrono::system_clock::now().time_since_epoch().count() / 1000000;
      for (int i = start; i <= end; ++i) {
        int duration = GetDuration(i);
        logFile << "mct{name=\"" << i 
                << "\", src=\"ht\", pid=\"" << 100 << "\"} " 
                << duration << " " << timestamp << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"de\", did=\"" << 0 << "\"} " 
                << duration << " " << (timestamp + 1) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"ht\", pid=\"" << 101 << "\"} " 
                << duration << " " << (timestamp + 2) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"de\", did=\"" << 1 << "\"} " 
                << duration << " " << (timestamp + 3) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"ht\", pid=\"" << 102 << "\"} " 
                << duration << " " << (timestamp + 4) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"de\", did=\"" << 2 << "\"} " 
                << duration << " " << (timestamp + 5) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"ht\", pid=\"" << 103 << "\"} " 
                << duration << " " << (timestamp + 6) << "\n";
        logFile << "mct{name=\"" << i 
                << "\", src=\"de\", did=\"" << 3 << "\"} " 
                << duration << " " << (timestamp + 7) << "\n";
        timestamp += 20;
      }
    }
};


class IPCMonitor {
public:
    using FabricManager = dynolog::ipcfabric::FabricManager;
    IPCMonitor(const std::string &exportPath = "",
               int32_t exportCnt = 20,
               const std::string& ipc_fabric_name = "dynolog");
    virtual ~IPCMonitor();

    void loop();
    void dataLoop();

public:
    virtual void processMsg(std::unique_ptr<ipcfabric::Message> msg);
    virtual void processDataMsg(std::unique_ptr<ipcfabric::Message> msg);
    void getLibkinetoOnDemandRequest(std::unique_ptr<ipcfabric::Message> msg);
    void registerLibkinetoContext(std::unique_ptr<ipcfabric::Message> msg);
    void setLogger(std::unique_ptr<Logger> logger);
    void LogData(const nlohmann::json& result);

    std::unique_ptr<ipcfabric::FabricManager> ipc_manager_;
    std::unique_ptr<ipcfabric::FabricManager> data_ipc_manager_;
    std::unique_ptr<Logger> logger_;

    std::unique_ptr<LoggerGenerator> loggerGenerator_;

  // friend class test_case_name##_##test_name##_Test
    friend class IPCMonitorTest_LibkinetoRegisterAndOndemandTest_Test;
private:
    std::string exportPath_;
};

} // namespace tracing
} // namespace dynolog
