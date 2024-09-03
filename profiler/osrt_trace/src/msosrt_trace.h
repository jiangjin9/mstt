#pragma once

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <stdlib.h>
#include <dlfcn.h>
#include <pthread.h>
#include <time.h>
#include <fcntl.h>
#include <unistd.h>
#include <limits.h>

#include "utils.h"

#define TRACE_API __attribute__((visibility("default")))
#define LOAD_FUNC(name, func_type)                                                \
    do {                                                                          \
        (real_##name) = reinterpret_cast<func_type>(dlsym(RTLD_NEXT, #name));     \
    } while (false)

#ifdef __cplusplus
extern "C" {
#endif
// memory func
TRACE_API void* malloc(size_t size);
TRACE_API void* realloc(void* ptr, size_t size);
TRACE_API void free(void* ptr);
TRACE_API void* mmap(void* addr, size_t length, int prot, int flags, int fd, off_t offset);
TRACE_API int munmap(void* addr, size_t length);
TRACE_API void* mremap(void* old_address, size_t old_size, size_t new_size, int flags, ... /* void *new_address */);
TRACE_API int msync(void* addr, size_t length, int flags);
TRACE_API int mprotect(void* addr, size_t len, int prot);
TRACE_API int brk(void* addr);
// pthread func
TRACE_API int pthread_mutex_lock(pthread_mutex_t* mutex);
TRACE_API int pthread_mutex_timedlock(pthread_mutex_t* mutex, const struct timespec* abstime);
TRACE_API int pthread_cond_signal(pthread_cond_t* cond);
TRACE_API int pthread_cond_broadcast(pthread_cond_t* cond);
TRACE_API int pthread_cond_wait(pthread_cond_t* cond, pthread_mutex_t* mutex);
TRACE_API int pthread_cond_timedwait(pthread_cond_t* cond, pthread_mutex_t* mutex, const struct timespec* abstime);
TRACE_API int pthread_rwlock_rdlock(pthread_rwlock_t* rwlock);
TRACE_API int pthread_rwlock_timedrdlock(pthread_rwlock_t* rwlock, const struct timespec* abstime);
TRACE_API int pthread_rwlock_wrlock(pthread_rwlock_t* rwlock);
TRACE_API int pthread_rwlock_timedwrlock(pthread_rwlock_t* rwlock, const struct timespec* abstime);
// exit func
TRACE_API void exit(int status) __attribute__((noreturn));
TRACE_API void _exit(int status) __attribute__((noreturn));
TRACE_API void _Exit(int status) __attribute__((noreturn));
#ifdef __cplusplus
}
#endif

using MallocFunc = void*(*)(size_t);
using ReallocFunc = void*(*)(void*, size_t);
using FreeFunc = void(*)(void*);
using MmapFunc = void*(*)(void*, size_t, int, int, int, off_t);
using MunmapFunc = int(*)(void*, size_t);
using MremapFunc = void*(*)(void*, size_t, size_t, int, ...);
using MsyncFunc = int(*)(void*, size_t, int);
using MprotectFunc = int(*)(void*, size_t, int);
using BrkFunc = int(*)(void*);
using PthreadMutexLockFunc = int(*)(pthread_mutex_t*);
using PthreadMutexTimedlockFunc = int(*)(pthread_mutex_t*, const struct timespec*);
using PthreadCondSignalFunc = int(*)(pthread_cond_t*);
using PthreadCondBroadcastFunc = int(*)(pthread_cond_t*);
using PthreadCondWaitFunc = int(*)(pthread_cond_t*, pthread_mutex_t*);
using PthreadCondTimedwaitFunc = int(*)(pthread_cond_t*, pthread_mutex_t*, const struct timespec*);
using PthreadRwlockRdlockFunc = int(*)(pthread_rwlock_t*);
using PthreadRwlockTimedrdlockFunc = int(*)(pthread_rwlock_t*, const struct timespec*);
using PthreadRwlockWrlockFunc = int(*)(pthread_rwlock_t*);
using PthreadRwlockTimedwrlockFunc = int(*)(pthread_rwlock_t*, const struct timespec*);

struct OSRTRecord {
    pid_t pid = 0;
    pid_t tid = 0;
    const char* function = nullptr;
    uint64_t start_time = 0;
    uint64_t duration = 0;
};

const uint64_t DEFAULT_THRESHOLD = 10 * 1000 * 1000; // 10ms

struct OSRTFunc {
    uint64_t threshold_ = DEFAULT_THRESHOLD;

    MallocFunc real_malloc = nullptr;
    ReallocFunc real_realloc = nullptr;
    FreeFunc real_free = nullptr;
    MmapFunc real_mmap = nullptr;
    MunmapFunc real_munmap = nullptr;
    MremapFunc real_mremap = nullptr;
    MsyncFunc real_msync = nullptr;
    MprotectFunc real_mprotect = nullptr;
    BrkFunc real_brk = nullptr;
    PthreadMutexLockFunc real_pthread_mutex_lock = nullptr;
    PthreadMutexTimedlockFunc real_pthread_mutex_timedlock = nullptr;
    PthreadCondSignalFunc real_pthread_cond_signal = nullptr;
    PthreadCondBroadcastFunc real_pthread_cond_broadcast = nullptr;
    PthreadCondWaitFunc real_pthread_cond_wait = nullptr;
    PthreadCondTimedwaitFunc real_pthread_cond_timedwait = nullptr;
    PthreadRwlockRdlockFunc real_pthread_rwlock_rdlock = nullptr;
    PthreadRwlockTimedrdlockFunc real_pthread_rwlock_timedrdlock = nullptr;
    PthreadRwlockWrlockFunc real_pthread_rwlock_wrlock = nullptr;
    PthreadRwlockTimedwrlockFunc real_pthread_rwlock_timedwrlock = nullptr;

    void loadFunc();
    void recordFunc(uint64_t start_time, uint64_t duration, const char* name);
    void dumpFunc();
};

extern OSRTFunc global_osrt_func;
