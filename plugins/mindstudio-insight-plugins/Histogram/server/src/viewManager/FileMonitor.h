/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef FILEMONITOR_H
#define FILEMONITOR_H
#include <condition_variable>
#include <mutex>
#include <thread>
#include <chrono>
#include <string>
#include <iostream>
#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else

#include <experimental/filesystem>

namespace fs = std::experimental::filesystem;
#endif
#include <unordered_set>
#include <vector>

namespace Insight::Histogram {
    class FileMonitor {
    public:
        FileMonitor() : monitoring(false) {}

        void StartMonitoring(const std::string& path) {
            directoryPath = path;
            monitoring = true;
            monitorThread = std::thread(&FileMonitor::MonitorDirectory, this);
        }

        void StopMonitoring() {
            {
                std::lock_guard<std::mutex> lock(mtx);
                newFiles.clear();
                monitoring = false;
            }
            cv.notify_one();
            if (monitorThread.joinable()) {
                monitorThread.join();
            }
        }

        std::vector<std::string> GetNewFiles() {
            std::lock_guard<std::mutex> lock(mtx);
            std::vector<std::string> files =newFiles;
            newFiles.clear();
            return files;
        }

    private:
        void MonitorDirectory() {
            std::unordered_set<std::string> existingFiles = GetAllFiles(directoryPath);
            bool keepMonitoring = true;
            while (keepMonitoring) {
                // 10000 表示等待10s
                std::this_thread::sleep_for(std::chrono::milliseconds(10000));
                std::unordered_set<std::string> currentFiles = GetAllFiles(directoryPath);
            
                {
                    std::lock_guard<std::mutex> lock(mtx);
                    if (!monitoring) {
                        keepMonitoring = false;  // Set the flag to exit the loop
                    } else {
                        for (const auto& file : currentFiles) {
                            if (existingFiles.find(file) == existingFiles.end()) {
                                newFiles.push_back(file);
                            }
                        }
                    }
                }
            
                existingFiles = std::move(currentFiles);
            }
        }

        std::unordered_set<std::string> GetAllFiles(const std::string& path,int depth, int maxDepth) {
            if (depth > maxDepth) {
                return;
            }
            std::unordered_set<std::string> files;
            try {
                for (const auto& entry : fs::directory_iterator(path)) {
                    if (fs::is_regular_file(entry.path())) {
                        files.insert(entry.path().string());
                    } else if (fs::is_directory(entry.path())) {
                        auto subFiles = GetAllFiles(entry.path().string(), depth + 1, maxDepth);
                        files.insert(subFiles.begin(), subFiles.end());
                    }
                }
            } catch (const fs::filesystem_error &e){
                std::cerr << "Error: " << e.what() << '\n';
            }
            return files;
        }

        std::string directoryPath;
        std::vector<std::string> newFiles;
        std::thread monitorThread;
        std::mutex mtx;
        std::condition_variable cv;
        bool monitoring;
    };
}
#endif //FILEMONITOR_H
