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
#include "file_func.h"
#include "socket_func.h"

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
// file func
TRACE_API int dup(int oldfd);
TRACE_API int dup2(int oldfd, int newfd);
TRACE_API int dup3(int oldfd, int newfd, int flags);
TRACE_API ssize_t tee(int fd_in, int fd_out, size_t len, unsigned int flags);
TRACE_API ssize_t splice(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags);
TRACE_API int fallocate(int fd, int mode, off_t offset, off_t len);
TRACE_API int fdatasync(int fildes);
TRACE_API int fsync(int fd);
TRACE_API int fcntl(int fd, int op, ...);
TRACE_API int flock(int fd, int op);
TRACE_API int lockf(int fd, int op, off_t len);
TRACE_API int truncate(const char* path, off_t length);
TRACE_API int ftruncate(int fildes, off_t length);
TRACE_API int ioctl(int fd, int op, ...);
TRACE_API int open(const char* pathname, int flags, ... /* mode_t mode */ );
TRACE_API int openat(int dirfd, const char* pathname, int flags, ... /* mode_t mode */ );
TRACE_API int pipe(int pipefd[2]);
TRACE_API int pipe2(int pipefd[2], int flags);
TRACE_API int mkfifo(const char* pathname, mode_t mode);
TRACE_API int mkfifoat(int dirfd, const char* pathname, mode_t mode);
TRACE_API ssize_t read(int fd, void* buf, size_t count);
TRACE_API ssize_t pread(int fd, void* buf, size_t count, off_t offset);
TRACE_API ssize_t readv(int fd, const struct iovec* iov, int iovcnt);
TRACE_API ssize_t preadv(int fd, const struct iovec* iov, int iovcnt, off_t offset);
TRACE_API ssize_t preadv2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags);
TRACE_API ssize_t write(int fd, const void* buf, size_t count);
TRACE_API ssize_t pwrite(int fd, const void* buf, size_t count, off_t offset);
TRACE_API ssize_t writev(int fd, const struct iovec* iov, int iovcnt);
TRACE_API ssize_t pwritev(int fd, const struct iovec* iov, int iovcnt, off_t offset);
TRACE_API ssize_t pwritev2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags);
TRACE_API ssize_t copy_file_range(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags);
TRACE_API void sync(void);
TRACE_API int syncfs(int fd);
TRACE_API int sync_file_range(int fd, off_t offset, off_t nbytes, unsigned int flags);
TRACE_API ssize_t vmsplice(int fd, const struct iovec* iov, size_t nr_segs, unsigned int flags);
TRACE_API ssize_t process_vm_readv(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                                   const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags);
TRACE_API ssize_t process_vm_writev(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                                    const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags);
TRACE_API int fclose(FILE* stream);
TRACE_API int fcloseall(void);
TRACE_API int fflush(FILE* stream);
TRACE_API int fgetc(FILE* stream);
TRACE_API char* fgets(char* s, int size, FILE* stream);
TRACE_API int fputc(int c, FILE* stream);
TRACE_API int fputs(const char* s, FILE* stream);
TRACE_API void flockfile(FILE* filehandle);
TRACE_API int ftrylockfile(FILE* filehandle);
TRACE_API void funlockfile(FILE* filehandle);
TRACE_API FILE* fopen(const char* pathname, const char* mode);
TRACE_API FILE* freopen(const char* pathname, const char* mode, FILE* stream);
TRACE_API size_t fread(void* ptr, size_t size, size_t nmemb, FILE* stream);
TRACE_API size_t fwrite(const void* ptr, size_t size, size_t nitems, FILE* stream);
TRACE_API ssize_t getdelim(char** lineptr, size_t* n, int delimiter, FILE* stream);
TRACE_API ssize_t getline(char** lineptr, size_t* n, FILE* stream);
TRACE_API int getc(FILE* stream);
TRACE_API int putc(int c, FILE* stream);
TRACE_API int getc_unlocked(FILE* stream);
TRACE_API int putc_unlocked(int c, FILE* stream);
TRACE_API int fflush_unlocked(FILE* stream);
TRACE_API int fgetc_unlocked(FILE* stream);
TRACE_API int fputc_unlocked(int c, FILE* stream);
TRACE_API size_t fread_unlocked(void* ptr, size_t size, size_t n, FILE* stream);
TRACE_API size_t fwrite_unlocked(const void* ptr, size_t size, size_t n, FILE* stream);
TRACE_API char* fgets_unlocked(char* s, int n, FILE* stream);
TRACE_API int fputs_unlocked(const char* s, FILE* stream);
// socket func
TRACE_API int socket(int domain, int type, int protocol);
TRACE_API int socketpair(int domain, int type, int protocol, int sv[2]);
TRACE_API int epoll_ctl(int epfd, int op, int fd, struct epoll_event* event);
TRACE_API int epoll_wait(int epfd, struct epoll_event* events, int maxevents, int timeout);
TRACE_API int epoll_pwait(int epfd, struct epoll_event* events, int maxevents, int timeout, const sigset_t* sigmask);
TRACE_API int select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, struct timeval* timeout);
TRACE_API int listen(int sockfd, int backlog);
TRACE_API int accept(int sockfd, struct sockaddr* addr, socklen_t* addrlen);
TRACE_API int accept4(int sockfd, struct sockaddr* addr, socklen_t* addrlen, int flags);
TRACE_API int bind(int sockfd, const struct sockaddr* addr, socklen_t addrlen);
TRACE_API int poll(struct pollfd* fds, nfds_t nfds, int timeout);
TRACE_API int ppoll(struct pollfd* fds, nfds_t nfds, const struct timespec* tmo_p, const sigset_t* sigmask);
TRACE_API ssize_t send(int sockfd, const void* buf, size_t len, int flags);
TRACE_API ssize_t sendto(int sockfd, const void* buf, size_t len, int flags, const struct sockaddr* dest_addr, socklen_t addrlen);
TRACE_API ssize_t sendmsg(int sockfd, const struct msghdr* msg, int flags);
TRACE_API int sendmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags);
TRACE_API ssize_t sendfile(int out_fd, int in_fd, off_t* offset, size_t count);
TRACE_API ssize_t recv(int sockfd, void* buf, size_t len, int flags);
TRACE_API ssize_t recvfrom(int sockfd, void* buf, size_t len, int flags, struct sockaddr* src_addr, socklen_t* addrlen);
TRACE_API ssize_t recvmsg(int sockfd, struct msghdr* msg, int flags);
TRACE_API int recvmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags, struct timespec* timeout);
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

    FileFuncProxy file_func;
    SocketFuncProxy socket_func;

    void loadFunc();
    void recordFunc(uint64_t start_time, uint64_t duration, const char* name);
    void dumpFunc();
};

extern OSRTFunc global_osrt_func;
