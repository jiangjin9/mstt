/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

#ifndef LOG_H
#define LOG_H

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <ctime>
#include <map>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <unistd.h>
#include <unordered_set>

namespace Utility {
    class Log {
    public:
        static constexpr uint8_t BUF_SIZE = 32;

        enum class LogLevel
        {
            DEBUG = 0,
            INFO,
            WARNING,
            ERROR
        };

        class LogStream {
        public:
            LogStream(LogLevel level, Log &logger) : level_(level), logger_(logger)
            {}

            LogStream(const LogStream &) = delete;
            LogStream &operator=(const LogStream &) = delete;

            LogStream(LogStream &&) = default;
            LogStream &operator=(LogStream &&) = default;

            ~LogStream()
            {
                if (logger_.CheckLogLevel(level_)) {
                    logger_.PrintLog(buffer_.str(), level_);
                }
            }

            template <typename T> LogStream &operator<<(T &&arg)
            {
                buffer_ << (std::forward<T>(arg));
                return *this;
            }

        private:
            std::ostringstream buffer_;
            LogLevel level_;
            Log &logger_;
        };

        static Log &GetInstance()
        {
            static Log instance;
            return instance;
        }

        LogStream DebugStream()
        {
            return LogStream(LogLevel::DEBUG, *this);
        }

        LogStream InfoStream()
        {
            return LogStream(LogLevel::INFO, *this);
        }

        LogStream WarningStream()
        {
            return LogStream(LogLevel::WARNING, *this);
        }

        LogStream ErrorStream()
        {
            return LogStream(LogLevel::ERROR, *this);
        }

        void SetLogLevel(int level)
        {
            logLv_ = level;
        }

        int GetLogLevel() const
        {
            return logLv_;
        }

        bool CheckLogLevel(LogLevel level) const
        {
            return static_cast<int>(level) >= logLv_;
        }

        void PrintLog(const std::string &msg, LogLevel lv)
        {
            std::lock_guard<std::mutex> lock(logMutex_);
            std::string filteredMsg = msg;
            filterSpecialChar(filteredMsg);
            char buf[BUF_SIZE];
            auto now = std::chrono::system_clock::now();
            std::time_t time = std::chrono::system_clock::to_time_t(now);
            std::tm *tm = std::localtime(&time);
            std::strftime(buf, sizeof(buf), "%Y-%m-%d %H:%M:%S", tm);
            printf("%s (msprobe) (PID %ld) [%s] %s\n", buf, GetPid(), LogLevelString.at(lv), filteredMsg.c_str());
            fflush(stdout);
        }

    private:
        Log() = default;
        ~Log() = default;

        static uint64_t GetPid()
        {
            return static_cast<uint64_t>(getpid());
        }

        void filterSpecialChar(std::string &msg)
        {
            for (const auto &s : SpecialChar) {
                size_t pos = 0;
                while ((pos = msg.find(s, pos)) != std::string::npos) {
                    msg.replace(pos, s.length(), "_");
                    pos += 1;
                }
            }
        }

        std::mutex logMutex_;
        int logLv_ = 1;

        const std::map<LogLevel, const char *> LogLevelString = {
            {LogLevel::DEBUG, "DEBUG"},
            {LogLevel::INFO, "INFO"},
            {LogLevel::WARNING, "WARNING"},
            {LogLevel::ERROR, "ERROR"},
        };

        const std::unordered_set<std::string> SpecialChar = {
            "\n",
            "\r",
            "\u007f",
            "\b",
            "\f",
            "\t",
            "\v",
            "\u000b",
            "%08",
            "%09",
            "%0a",
            "%0b",
            "%0c",
            "%0d",
            "%7f",
            "//",
            "\\",
            "&",
        };
    };

#define LOG_DEBUG Utility::Log::GetInstance().DebugStream()
#define LOG_INFO Utility::Log::GetInstance().InfoStream()
#define LOG_WARNING Utility::Log::GetInstance().WarningStream()
#define LOG_ERROR Utility::Log::GetInstance().ErrorStream()
} // namespace Utility

#endif // LOG_H
