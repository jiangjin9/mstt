#include "file_func.h"

#include <stdarg.h>

#include "msosrt_trace.h"

void FileFuncProxy::loadFunc()
{
    LOAD_FUNC(dup, DupFunc);
    LOAD_FUNC(dup2, Dup2Func);
    LOAD_FUNC(dup3, Dup3Func);
    LOAD_FUNC(tee, TeeFunc);
    LOAD_FUNC(splice, SpliceFunc);
    LOAD_FUNC(fallocate, FallocateFunc);
    LOAD_FUNC(fdatasync, FdatasyncFunc);
    LOAD_FUNC(fsync, FsyncFunc);
    LOAD_FUNC(fcntl, FcntlFunc);
    LOAD_FUNC(flock, FlockFunc);
    LOAD_FUNC(lockf, LockfFunc);
    LOAD_FUNC(truncate, TruncateFunc);
    LOAD_FUNC(ftruncate, FtruncateFunc);
    LOAD_FUNC(ioctl, IoctlFunc);
    LOAD_FUNC(open, OpenFunc);
    LOAD_FUNC(openat, OpenatFunc);
    LOAD_FUNC(pipe, PipeFunc);
    LOAD_FUNC(pipe2, Pipe2Func);
    LOAD_FUNC(mkfifo, MkfifoFunc);
    LOAD_FUNC(mkfifoat, MkfifoatFunc);
    LOAD_FUNC(read, ReadFunc);
    LOAD_FUNC(pread, PreadFunc);
    LOAD_FUNC(readv, ReadvFunc);
    LOAD_FUNC(preadv, PreadvFunc);
    LOAD_FUNC(preadv2, Preadv2Func);
    LOAD_FUNC(write, WriteFunc);
    LOAD_FUNC(pwrite, PwriteFunc);
    LOAD_FUNC(writev, WritevFunc);
    LOAD_FUNC(pwritev, PwritevFunc);
    LOAD_FUNC(pwritev2, Pwritev2Func);
    LOAD_FUNC(copy_file_range, CopyFileRangeFunc);
    LOAD_FUNC(sync, SyncFunc);
    LOAD_FUNC(syncfs, SyncfsFunc);
    LOAD_FUNC(sync_file_range, SyncFileRangeFunc);
    LOAD_FUNC(vmsplice, VmspliceFunc);
    LOAD_FUNC(process_vm_readv, ProcessVmReadvFunc);
    LOAD_FUNC(process_vm_writev, ProcessVmWritevFunc);
    LOAD_FUNC(fclose, FcloseFunc);
    LOAD_FUNC(fcloseall, FcloseallFunc);
    LOAD_FUNC(fflush, FflushFunc);
    LOAD_FUNC(fgetc, FgetcFunc);
    LOAD_FUNC(fgets, FgetsFunc);
    LOAD_FUNC(fputc, FputcFunc);
    LOAD_FUNC(fputs, FputsFunc);
    LOAD_FUNC(flockfile, FlockfileFunc);
    LOAD_FUNC(ftrylockfile, FtrylockfileFunc);
    LOAD_FUNC(funlockfile, FunlockfileFunc);
    LOAD_FUNC(fopen, FopenFunc);
    LOAD_FUNC(freopen, FreopenFunc);
    LOAD_FUNC(fread, FreadFunc);
    LOAD_FUNC(fwrite, FwriteFunc);
    LOAD_FUNC(getdelim, GetdelimFunc);
    LOAD_FUNC(getline, GetlineFunc);
    LOAD_FUNC(getc, GetcFunc);
    LOAD_FUNC(putc, PutcFunc);
    LOAD_FUNC(getc_unlocked, GetcUnlockedFunc);
    LOAD_FUNC(putc_unlocked, PutcUnlockedFunc);
    LOAD_FUNC(fflush_unlocked, FflushUnlockedFunc);
    LOAD_FUNC(fgetc_unlocked, FgetcUnlockedFunc);
    LOAD_FUNC(fputc_unlocked, FputcUnlockedFunc);
    LOAD_FUNC(fread_unlocked, FreadUnlockedFunc);
    LOAD_FUNC(fwrite_unlocked, FwriteUnlockedFunc);
    LOAD_FUNC(fgets_unlocked, FgetsUnlockedFunc);
    LOAD_FUNC(fputs_unlocked, FputsUnlockedFunc);
}

int dup(int oldfd)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_dup(oldfd);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int dup2(int oldfd, int newfd)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_dup2(oldfd, newfd);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int dup3(int oldfd, int newfd, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_dup3(oldfd, newfd, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t tee(int fd_in, int fd_out, size_t len, unsigned int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_tee(fd_in, fd_out, len, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t splice(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_splice(fd_in, off_in, fd_out, off_out, len, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fallocate(int fd, int mode, off_t offset, off_t len)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fallocate(fd, mode, offset, len);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fdatasync(int fildes)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fdatasync(fildes);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fsync(int fd)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fsync(fd);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fcntl(int fd, int op, ...)
{
    global_osrt_func.loadFunc();
    va_list args;
    va_start(args, op);
    void* arg = va_arg(args, void*);
    va_end(args);
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fcntl(fd, op, arg);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int flock(int fd, int op)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_flock(fd, op);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int lockf(int fd, int op, off_t len)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_lockf(fd, op, len);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int truncate(const char* path, off_t length)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_truncate(path, length);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int ftruncate(int fildes, off_t length)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_ftruncate(fildes, length);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int ioctl(int fd, int op, ...)
{
    global_osrt_func.loadFunc();
    va_list args;
    va_start(args, op);
    void* arg = va_arg(args, void*);
    va_end(args);
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_ioctl(fd, op, arg);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int open(const char* pathname, int flags, ...)
{
    global_osrt_func.loadFunc();
    va_list args;
    va_start(args, flags);
    mode_t arg = va_arg(args, mode_t);
    va_end(args);
    uint64_t start_time = nsec_now();
    auto ret = arg ? global_osrt_func.file_func.real_open(pathname, flags, arg) : global_osrt_func.file_func.real_open(pathname, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int openat(int dirfd, const char *pathname, int flags, ...)
{
    global_osrt_func.loadFunc();
    va_list args;
    va_start(args, flags);
    mode_t arg = va_arg(args, mode_t);
    va_end(args);
    uint64_t start_time = nsec_now();
    auto ret = arg ? global_osrt_func.file_func.real_openat(dirfd, pathname, flags, arg) : global_osrt_func.file_func.real_openat(dirfd, pathname, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pipe(int pipefd[2])
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pipe(pipefd);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int pipe2(int pipefd[2], int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pipe2(pipefd, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int mkfifo(const char* pathname, mode_t mode)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_mkfifo(pathname, mode);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int mkfifoat(int dirfd, const char* pathname, mode_t mode)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_mkfifoat(dirfd, pathname, mode);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t read(int fd, void* buf, size_t count)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_read(fd, buf, count);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t pread(int fd, void* buf, size_t count, off_t offset)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pread(fd, buf, count, offset);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t readv(int fd, const struct iovec* iov, int iovcnt)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_readv(fd, iov, iovcnt);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t preadv(int fd, const struct iovec* iov, int iovcnt, off_t offset)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_preadv(fd, iov, iovcnt, offset);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t preadv2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_preadv2(fd, iov, iovcnt, offset, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t write(int fd, const void* buf, size_t count)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_write(fd, buf, count);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t pwrite(int fd, const void* buf, size_t count, off_t offset)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pwrite(fd, buf, count, offset);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t writev(int fd, const struct iovec* iov, int iovcnt)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_writev(fd, iov, iovcnt);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t pwritev(int fd, const struct iovec* iov, int iovcnt, off_t offset)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pwritev(fd, iov, iovcnt, offset);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t pwritev2(int fd, const struct iovec* iov, int iovcnt, off_t offset, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_pwritev2(fd, iov, iovcnt, offset, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t copy_file_range(int fd_in, off_t* off_in, int fd_out, off_t* off_out, size_t len, unsigned int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_copy_file_range(fd_in, off_in, fd_out, off_out, len, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void sync(void)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    global_osrt_func.file_func.real_sync();
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
}

int syncfs(int fd)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_syncfs(fd);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int sync_file_range(int fd, off_t offset, off_t nbytes, unsigned int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_sync_file_range(fd, offset, nbytes, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t vmsplice(int fd, const struct iovec* iov, size_t nr_segs, unsigned int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_vmsplice(fd, iov, nr_segs, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t process_vm_readv(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                         const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_process_vm_readv(pid, local_iov, liovcnt, remote_iov, riovcnt, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t process_vm_writev(pid_t pid, const struct iovec* local_iov, unsigned long liovcnt,
                          const struct iovec* remote_iov, unsigned long riovcnt, unsigned long flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_process_vm_writev(pid, local_iov, liovcnt, remote_iov, riovcnt, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fclose(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fclose(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fcloseall(void)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fcloseall();
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fflush(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fflush(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fgetc(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fgetc(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

char* fgets(char* s, int size, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    char* ret = global_osrt_func.file_func.real_fgets(s, size, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fputc(int c, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fputc(c, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fputs(const char* s, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fputs(s, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void flockfile(FILE* filehandle)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    global_osrt_func.file_func.real_flockfile(filehandle);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
}

int ftrylockfile(FILE* filehandle)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_ftrylockfile(filehandle);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

void funlockfile(FILE* filehandle)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    global_osrt_func.file_func.real_funlockfile(filehandle);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
}

FILE* fopen(const char* pathname, const char* mode)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fopen(pathname, mode);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

FILE* freopen(const char* pathname, const char* mode, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_freopen(pathname, mode, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

size_t fread(void* ptr, size_t size, size_t nmemb, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fread(ptr, size, nmemb, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

size_t fwrite(const void* ptr, size_t size, size_t nitems, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fwrite(ptr, size, nitems, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t getdelim(char** lineptr, size_t* n, int delimiter, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_getdelim(lineptr, n, delimiter, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t getline(char** lineptr, size_t* n, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_getline(lineptr, n, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int getc(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_getc(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int putc(int c, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_putc(c, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int getc_unlocked(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_getc_unlocked(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int putc_unlocked(int c, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_putc_unlocked(c, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fflush_unlocked(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fflush_unlocked(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fgetc_unlocked(FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fgetc_unlocked(stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fputc_unlocked(int c, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fputc_unlocked(c, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

size_t fread_unlocked(void* ptr, size_t size, size_t n, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fread_unlocked(ptr, size, n, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

size_t fwrite_unlocked(const void* ptr, size_t size, size_t n, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fwrite_unlocked(ptr, size, n, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

char* fgets_unlocked(char* s, int n, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    char* ret = global_osrt_func.file_func.real_fgets_unlocked(s, n, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int fputs_unlocked(const char* s, FILE* stream)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.file_func.real_fputs_unlocked(s, stream);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}
