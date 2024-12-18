/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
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
        for (const auto& entry : fs::recursive_directory_iterator(dirPath)) {
            const auto& path = entry.path();
            if (fs::is_regular_file(path)) {
                fileList.push_back(path.string());
            }
        }
        return fileList;
    }
}

#endif //FILEUTILS_H
