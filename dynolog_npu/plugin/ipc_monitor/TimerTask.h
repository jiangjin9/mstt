#ifndef TIMER_TASK_H
#define TIMER_TASK_H

#include <iostream>
#include <thread>
#include <chrono>
#include <atomic>
#include <condition_variable>
#include <mutex>

namespace dynolog_npu {
namespace ipc_monitor {
class TimerTask {
public:
    TimerTask(int interval)
        : name(name), interval(interval), running(false), manual_trigger(false) {}

    ~TimerTask()
    {
        Stop();
    }

    void Run() {
        if (running) {
            std::cerr << "Timer task is already running." << std::endl;
            return;
        }
        running = true;
        taskThread = std::thread(&TimerTask::timerTask, this);
    }

    void Trigger() {
        std::unique_lock<std::mutex> lock(cv_mutex);
        manual_trigger = true;
        cv.notify_one();
    }

    // 停止定时任务
    void Stop() {
        if (!running) {
            std::cerr << "Timer task is not running." << std::endl;
            return;
        }

        running = false;
        cv.notify_one();
        taskThread.join();
    }

private:
    // 定时任务线程函数
    void TaskRun() {
        std::cout << name << " Timer task started." << std::endl;
        while (running) {
            cv_.wait_for(lock. std::chrono::seconds(3), [&] {return manual_trigger || !running;});
            if (!running) {
                break;
            }
            if (manual_trigger) {
                manual_trigger = false;
            } else if (running) {
                ExecuteTask();
            }
        }
        std::cout << name << " Timer task stopped." << std::endl;
    }

    int interval;
    std::string name;
    std::condition_variable cv;
    std::mutex cv_mutex;
    bool manual_trigger;
    std::atomic<bool> running;
    std::thread taskThread;
};
    
}
}
#endif