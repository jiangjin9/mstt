#include "osrt_trace.h"

#include <stdarg.h>
#include <string.h>
#include <stdio.h>
#include <inttypes.h>
#include <errno.h>
#include <limits.h>
#include <atomic>
#include <mutex>

#if !defined (__linux__) || !defined(__GLIBC__)
#error "This tool only works on Linux!"
#endif

#ifdef __cplusplus
extern "C" {
#endif
static void setup_trace() __attribute ((constructor));
static void end_trace() __attribute ((destructor));
#ifdef __cplusplus
}
#endif

// Special handling exit func
static void (*real_exit)(int status) __attribute__((noreturn)) = nullptr;
static void (*real__exit)(int status) __attribute__((noreturn)) = nullptr;
static void (*real__Exit)(int status) __attribute__((noreturn)) = nullptr;

static __thread bool recursive = false;
static volatile bool initialized = false;

const char* DUMP_FILE = "msosrt_trace_";
char EXPORT_PATH[PATH_MAX];

const size_t RECORD_LENGTH = 512 * 1024;
struct {
    OSRTRecord data_[RECORD_LENGTH];
    std::atomic<size_t> index_{0};
    bool is_full_ = false;

    void recordData(const char* function, uint64_t start_time, uint64_t duration) 
    {
        size_t index = index_.load(std::memory_order_relaxed);
        if (index + 1 >= RECORD_LENGTH) {
            index_.store(0, std::memory_order_relaxed);
            is_full_ = true;
        } else {
            index_.fetch_add(1, std::memory_order_relaxed);
        }
        auto& record = data_[index];
        record.pid = getpid();
        record.tid = gettid();
        record.function = function;
        record.start_time = start_time;
        record.duration = duration;
    }

    size_t size()
    {
        return is_full_ ? RECORD_LENGTH : index_.load(std::memory_order_relaxed);
    }

    bool hasValidData()
    {
        pid_t pid = getpid();
        for (size_t i = 0, len = size(); i < len; ++i) {
            if (data_[i].pid == pid && data_[i].function != nullptr) {
                return true;
            }
        }
        return false;
    }
}OSRT_RECORD_QUEUE;

OSRTFunc global_osrt_func;

void OSRTFunc::loadFunc()
{
    static volatile bool loaded = false;
    if (LIKELY(loaded))
        return;
    recursive = true;
    LOAD_FUNC(malloc, MallocFunc);
    LOAD_FUNC(realloc, ReallocFunc);
    LOAD_FUNC(free, FreeFunc);
    LOAD_FUNC(mmap, MmapFunc);
    LOAD_FUNC(munmap, MunmapFunc);
    LOAD_FUNC(mremap, MremapFunc);
    LOAD_FUNC(msync, MsyncFunc);
    LOAD_FUNC(mprotect, MprotectFunc);
    LOAD_FUNC(brk, BrkFunc);
    
    LOAD_FUNC(pthread_mutex_lock, PthreadMutexLockFunc);
    LOAD_FUNC(pthread_mutex_timedlock, PthreadMutexTimedlockFunc);
    LOAD_FUNC(pthread_cond_signal, PthreadCondSignalFunc);
    LOAD_FUNC(pthread_cond_broadcast, PthreadCondBroadcastFunc);
    LOAD_FUNC(pthread_cond_wait, PthreadCondWaitFunc);
    LOAD_FUNC(pthread_cond_timedwait, PthreadCondTimedwaitFunc);
    LOAD_FUNC(pthread_rwlock_rdlock, PthreadRwlockRdlockFunc);
    LOAD_FUNC(pthread_rwlock_timedrdlock, PthreadRwlockTimedrdlockFunc);
    LOAD_FUNC(pthread_rwlock_wrlock, PthreadRwlockWrlockFunc);
    LOAD_FUNC(pthread_rwlock_timedwrlock, PthreadRwlockTimedwrlockFunc);

    real_exit = reinterpret_cast<decltype(real_exit)>(dlsym(RTLD_NEXT, "exit"));
    real__exit = reinterpret_cast<decltype(real__exit)>(dlsym(RTLD_NEXT, "_exit"));
    real__Exit = reinterpret_cast<decltype(real__Exit)>(dlsym(RTLD_NEXT, "_Exit"));

    io_func.loadFunc();
    socket_func.loadFunc();
    miscellaneous_func.loadFunc();

    loaded = true;
    recursive = false;
}

void OSRTFunc::recordFunc(uint64_t start_time, uint64_t duration, const char* name)
{
    if (UNLIKELY(!initialized || recursive)) {
        return;
    }
    if (UNLIKELY(duration >= threshold_)) {
        recursive = true;
        OSRT_RECORD_QUEUE.recordData(name, start_time, duration);
        recursive = false;
    }
}

void OSRTFunc::dumpFunc()
{
    if (!initialized) {
        return;
    }
    static std::mutex dump_mutex;
    static bool dumped = false;
    const size_t PROCESS_NAME_MAXLEN = 32;

    std::lock_guard<std::mutex> lock(dump_mutex);
    if (!dumped)
    {
        recursive = true;
        if (OSRT_RECORD_QUEUE.hasValidData()) {
            std::string dump_file;
            pid_t pid = getpid();
            char process_name[PROCESS_NAME_MAXLEN] = {0};
            if (pthread_getname_np(pthread_self(), process_name, PROCESS_NAME_MAXLEN) != 0) {
                dump_file = std::string(EXPORT_PATH) + "/" + DUMP_FILE + std::to_string(pid) + ".csv";
            } else {
                dump_file = std::string(EXPORT_PATH) + "/" + DUMP_FILE + std::to_string(pid) + "_" + process_name + ".csv";
            }
            if (!PathUtils::IsFileExist(dump_file) && !PathUtils::CreateFile(dump_file)) {
                fprintf(stderr, "Create osrt trace file failed.\n");
                recursive = false;
                return;
            }
            auto fd = fopen(dump_file.c_str(), "ab");
            if (fd == nullptr) {
                recursive = false;
                return;
            }
            fprintf(fd, "%s\n", "Pid,Tid,Function,StartTime(ns),Duration(ns)");
            for (size_t i = 0, len = OSRT_RECORD_QUEUE.size(); i < len; ++i) {
                if (OSRT_RECORD_QUEUE.data_[i].pid == pid && OSRT_RECORD_QUEUE.data_[i].function != nullptr) {
                    fprintf(fd, "%" PRIdMAX ",%" PRIdMAX ",%s,%" PRIu64 ",%" PRIu64 "\n",
                                static_cast<long>(pid),
                                static_cast<long>(OSRT_RECORD_QUEUE.data_[i].tid),
                                OSRT_RECORD_QUEUE.data_[i].function,
                                OSRT_RECORD_QUEUE.data_[i].start_time,
                                OSRT_RECORD_QUEUE.data_[i].duration);
                }
            }
            fclose(fd);
        }
        recursive = false;
    }
    dumped = true;
}

static void setup_trace()
{
    if (LIKELY(initialized)) {
        return;
    }
    global_osrt_func.loadFunc();
    initialized = true;

    recursive = true;
    const char* threshold_env_val = getenv("OSRT_TRACE_THRESHOLD");
    uint64_t threshold = 0;
    if (threshold_env_val == nullptr || str_to_u64(threshold_env_val, threshold) != 0) {
        fprintf(stderr, "Parse OSRT_TRACE_THRESHOLD failed, use default value\n");
    } else {
        global_osrt_func.threshold_ = threshold;
    }

    const char* export_path_env_val = getenv("OSRT_EXPORT_PATH");
    std::string dump_path;
    if (export_path_env_val != nullptr) {
        dump_path = export_path_env_val;
    } else {
        fprintf(stderr, "Parse OSRT_EXPORT_PATH failed, data will export to current working directory\n");
        char cwd_path[PATH_MAX] = {0};
        if (getcwd(cwd_path, PATH_MAX) != nullptr) {
            dump_path = cwd_path;
        }
    }
    std::string abs_path = PathUtils::RelativeToAbsPath(dump_path);
    if (PathUtils::DirPathCheck(abs_path)) {
        std::string real_path = PathUtils::RealPath(abs_path);
        strncpy(EXPORT_PATH, real_path.c_str(), PATH_MAX);
    } else {
        fprintf(stderr, "Invalid export path, data will not be exported.\n");
    }
    recursive = false;
}

static void end_trace()
{
    global_osrt_func.dumpFunc();
}

void* malloc(size_t size)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        void* ptr = global_osrt_func.real_malloc(size);
        return ptr;
    }
    uint64_t start_time = nsec_now();
    void* ret = global_osrt_func.real_malloc(size);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void* realloc(void* ptr, size_t size)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        void* new_ptr = global_osrt_func.real_realloc(ptr, size);
        return new_ptr;
    }
    uint64_t start_time = nsec_now();
    void* ret = global_osrt_func.real_realloc(ptr, size);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void free(void* ptr)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    global_osrt_func.real_free(ptr);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
}

void* mmap(void* addr, size_t length, int prot, int flags, int fd, off_t offset)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    void* ret = global_osrt_func.real_mmap(addr, length, prot, flags, fd, offset);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void* mremap(void* old_address, size_t old_size, size_t new_size, int flags, ...)
{
    global_osrt_func.loadFunc();
    va_list args;
    va_start(args, flags);
    void* arg = va_arg(args, void*);
    va_end(args);
    uint64_t start_time = nsec_now();
    void* ret = global_osrt_func.real_mremap(old_address, old_size, new_size, flags, arg);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int munmap(void* addr, size_t length)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_munmap(addr, length);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int msync(void* addr, size_t length, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_msync(addr, length, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int mprotect(void* addr, size_t len, int prot)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_mprotect(addr, len, prot);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int brk(void* addr)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_brk(addr);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_mutex_lock(pthread_mutex_t* mutex)
{
    if (UNLIKELY(!initialized && recursive)) {
        // During the initialization phase we might be called inside of dlsym().
        // Since we'd enter an endless loop if we tried to resolved the real
        // pthread_mutex_lock() here then we simply fake the lock which should
        // be safe since no thread can be running yet.
        return 0;
    }
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_mutex_lock(mutex);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_mutex_timedlock(pthread_mutex_t* mutex, const struct timespec* abstime)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_mutex_timedlock(mutex, abstime);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_mutex_timedlock(mutex, abstime);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_cond_signal(pthread_cond_t* cond)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_cond_signal(cond);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_cond_signal(cond);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_cond_broadcast(pthread_cond_t* cond)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_cond_broadcast(cond);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_cond_broadcast(cond);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_cond_wait(pthread_cond_t* cond, pthread_mutex_t* mutex)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_cond_wait(cond, mutex);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_cond_wait(cond, mutex);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_cond_timedwait(pthread_cond_t* cond, pthread_mutex_t* mutex, const struct timespec* abstime)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_cond_timedwait(cond, mutex, abstime);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_cond_timedwait(cond, mutex, abstime);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_rwlock_rdlock(pthread_rwlock_t* rwlock)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_rwlock_rdlock(rwlock);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_rwlock_rdlock(rwlock);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_rwlock_timedrdlock(pthread_rwlock_t* rwlock, const struct timespec* abstime)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_rwlock_timedrdlock(rwlock, abstime);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_rwlock_timedrdlock(rwlock, abstime);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_rwlock_wrlock(pthread_rwlock_t* rwlock)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        global_osrt_func.real_pthread_rwlock_wrlock(rwlock);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_rwlock_wrlock(rwlock);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pthread_rwlock_timedwrlock(pthread_rwlock_t* rwlock, const struct timespec* abstime)
{
    global_osrt_func.loadFunc();
    if (UNLIKELY(recursive)) {
        return global_osrt_func.real_pthread_rwlock_timedwrlock(rwlock, abstime);
    }
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.real_pthread_rwlock_timedwrlock(rwlock, abstime);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void exit(int status)
{
    if (LIKELY(initialized)) {
        global_osrt_func.dumpFunc();
    }
    real_exit(status);
}

void _exit(int status)
{
    if (LIKELY(initialized)) {
        global_osrt_func.dumpFunc();
    }
    real__exit(status);
}

void _Exit(int status)
{
    if (LIKELY(initialized)) {
        global_osrt_func.dumpFunc();
    }
    real__Exit(status);
}
