/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
*/
#ifndef FILEUTILS_H
#define FILEUTILS_H

#include <vector>
#include <string>
#include "iostream"
#ifdef _WIN32
#include <filesystem>
namespace fs = std::filesystem;
#else

#include <experimental/filesystem>

namespace fs = std::experimental::filesystem;
#endif

namespace  Insight::Histogram::util {

    inline static std::vector<std::string> GetListFilesInDirectory(const fs::path& dirPath) {
        std::vector<std::string> fileList;
        if (!fs::exists(dirPath) || !fs::is_directory(dirPath)) {
            std::cerr << "Error: path does not exist or is not a directory." << std::endl;
            return fileList;
        }
        // 0 表示递归深度  10 表示递归深度最大是10
        ProcessDirectory(dirPath, 0, 10, fileList);
        return fileList;
    }

    void ProcessDirectory(const fs::path& forderPath, int depth, int MaxDepth, std::vector<std::string> fileList) {
        if (depth > MaxDepth) return;
        for (const auto& entry : fs::directory_iterator(forderPath)) {
            if (fs::is_symlink(entry)) {
                continue;
            }
            if (fs::is_regular_file(entry)) {
                fileList.push_back(entry.path().string());
            } else if (fs::is_directory(entry)) {
                ProcessDirectory(entry.path(), depth + 1, MaxDepth, fileList);
            }
        }
    }
}

#endif //FILEUTILS_H
