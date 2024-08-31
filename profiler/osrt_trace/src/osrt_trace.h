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
#include "io_func.h"
#include "socket_func.h"
#include "miscellaneous_func.h"

#define LOAD_FUNC(name, func_type)                                                \
    do {                                                                          \
        (real_##name) = reinterpret_cast<func_type>(dlsym(RTLD_NEXT, #name));     \
    } while (false)

#ifdef __cplusplus
extern "C" {
#endif
// memory func
void* malloc(size_t size);
void* realloc(void* ptr, size_t size);
void free(void* ptr);
void* mmap(void* addr, size_t length, int prot, int flags, int fd, off_t offset);
int munmap(void* addr, size_t length);
void* mremap(void* old_address, size_t old_size, size_t new_size, int flags, ... /* void *new_address */);
int msync(void* addr, size_t length, int flags);
int mprotect(void* addr, size_t len, int prot);
int brk(void* addr);
// io func
int dup(int oldfd);
int dup2(int oldfd, int newfd);
int dup3(int oldfd, int newfd, int flags);
ssize_t tee(int fd_in, int fd_out, size_t len, unsigned int flags);
ssize_t splice(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags);
int fallocate(int fd, int mode, off_t offset, off_t len);
int fdatasync(int fildes);
int fsync(int fd);
int fcntl(int fd, int op, ...);
int flock(int fd, int op);
int lockf(int fd, int op, off_t len);
int truncate(const char* path, off_t length);
int ftruncate(int fildes, off_t length);
int ioctl(int fd, int op, ...);
int open(const char* pathname, int flags, ... /* mode_t mode */ );
int openat(int dirfd, const char* pathname, int flags, ... /* mode_t mode */ );
int pipe(int pipefd[2]);
int pipe2(int pipefd[2], int flags);
int mkfifo(const char* pathname, mode_t mode);
int mkfifoat(int dirfd, const char* pathname, mode_t mode);
ssize_t read(int fd, void* buf, size_t count);
ssize_t pread(int fd, void* buf, size_t count, off_t offset);
ssize_t readv(int fd, const struct iovec* iov, int iovcnt);
ssize_t preadv(int fd, const struct iovec* iov, int iovcnt, off_t offset);
ssize_t preadv2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags);
ssize_t write(int fd, const void* buf, size_t count);
ssize_t pwrite(int fd, const void* buf, size_t count, off_t offset);
ssize_t writev(int fd, const struct iovec* iov, int iovcnt);
ssize_t pwritev(int fd, const struct iovec* iov, int iovcnt, off_t offset);
ssize_t pwritev2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags);
ssize_t copy_file_range(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags);
void sync(void);
int syncfs(int fd);
int sync_file_range(int fd, off_t offset, off_t nbytes, unsigned int flags);
ssize_t vmsplice(int fd, const struct iovec* iov, size_t nr_segs, unsigned int flags);
ssize_t process_vm_readv(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                         const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags);
ssize_t process_vm_writev(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                          const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags);
int fclose(FILE* stream);
int fcloseall(void);
int fflush(FILE* stream);
int fgetc(FILE* stream);
char* fgets(char* s, int size, FILE* stream);
int fputc(int c, FILE* stream);
int fputs(const char* s, FILE* stream);
void flockfile(FILE* filehandle);
int ftrylockfile(FILE* filehandle);
void funlockfile(FILE* filehandle);
FILE* fopen(const char* pathname, const char* mode);
FILE* freopen(const char* pathname, const char* mode, FILE* stream);
size_t fread(void* ptr, size_t size, size_t nmemb, FILE* stream);
size_t fwrite(const void* ptr, size_t size, size_t nitems, FILE* stream);
ssize_t getdelim(char** lineptr, size_t* n, int delimiter, FILE* stream);
ssize_t getline(char** lineptr, size_t* n, FILE* stream);
int getc(FILE* stream);
int putc(int c, FILE* stream);
int getc_unlocked(FILE* stream);
int putc_unlocked(int c, FILE* stream);
int fflush_unlocked(FILE* stream);
int fgetc_unlocked(FILE* stream);
int fputc_unlocked(int c, FILE* stream);
size_t fread_unlocked(void* ptr, size_t size, size_t n, FILE* stream);
size_t fwrite_unlocked(const void* ptr, size_t size, size_t n, FILE* stream);
char* fgets_unlocked(char* s, int n, FILE* stream);
int fputs_unlocked(const char* s, FILE* stream);
// socket func
int socket(int domain, int type, int protocol);
int socketpair(int domain, int type, int protocol, int sv[2]);
int epoll_ctl(int epfd, int op, int fd, struct epoll_event* event);
int epoll_wait(int epfd, struct epoll_event* events, int maxevents, int timeout);
int epoll_pwait(int epfd, struct epoll_event* events, int maxevents, int timeout, const sigset_t* sigmask);
int select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, struct timeval* timeout);
int listen(int sockfd, int backlog);
int accept(int sockfd, struct sockaddr* addr, socklen_t* addrlen);
int accept4(int sockfd, struct sockaddr* addr, socklen_t* addrlen, int flags);
int bind(int sockfd, const struct sockaddr* addr, socklen_t addrlen);
int poll(struct pollfd* fds, nfds_t nfds, int timeout);
int ppoll(struct pollfd* fds, nfds_t nfds, const struct timespec* tmo_p, const sigset_t* sigmask);
ssize_t send(int sockfd, const void* buf, size_t len, int flags);
ssize_t sendto(int sockfd, const void* buf, size_t len, int flags, const struct sockaddr* dest_addr, socklen_t addrlen);
ssize_t sendmsg(int sockfd, const struct msghdr* msg, int flags);
int sendmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags);
ssize_t sendfile(int out_fd, int in_fd, off_t* offset, size_t count);
ssize_t recv(int sockfd, void* buf, size_t len, int flags);
ssize_t recvfrom(int sockfd, void* buf, size_t len, int flags, struct sockaddr* src_addr, socklen_t* addrlen);
ssize_t recvmsg(int sockfd, struct msghdr* msg, int flags);
int recvmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags, struct timespec* timeout);
// pthread func
int pthread_mutex_lock(pthread_mutex_t* mutex);
int pthread_mutex_timedlock(pthread_mutex_t* mutex, const struct timespec* abstime);
int pthread_cond_signal(pthread_cond_t* cond);
int pthread_cond_broadcast(pthread_cond_t* cond);
int pthread_cond_wait(pthread_cond_t* cond, pthread_mutex_t* mutex);
int pthread_cond_timedwait(pthread_cond_t* cond, pthread_mutex_t* mutex, const struct timespec* abstime);
int pthread_rwlock_rdlock(pthread_rwlock_t* rwlock);
int pthread_rwlock_timedrdlock(pthread_rwlock_t* rwlock, const struct timespec* abstime);
int pthread_rwlock_wrlock(pthread_rwlock_t* rwlock);
int pthread_rwlock_timedwrlock(pthread_rwlock_t* rwlock, const struct timespec* abstime);
// other func
int kill(pid_t pid, int sig);
int killpg(int pgrp, int sig);
// exit func
void exit(int status) __attribute__((noreturn));
void _exit(int status) __attribute__((noreturn));
void _Exit(int status) __attribute__((noreturn));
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

    IoFuncProxy io_func;
    SocketFuncProxy socket_func;
    MiscellaneousFuncProxy miscellaneous_func;

    void loadFunc();
    void recordFunc(uint64_t start_time, uint64_t duration, const char* name);
    void dumpFunc();
};

extern OSRTFunc global_osrt_func;
