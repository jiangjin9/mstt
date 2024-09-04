#pragma once

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <stdio.h>
#include <sys/types.h>
#include <sys/uio.h>

using DupFunc = int(*)(int);
using Dup2Func = int(*)(int, int);
using Dup3Func = int(*)(int, int, int);
using TeeFunc = ssize_t(*)(int, int, size_t, unsigned int);
using SpliceFunc = ssize_t(*)(int, off_t*, int, off_t*, size_t, unsigned int);
using FallocateFunc = int(*)(int, int, off_t, off_t);
using FdatasyncFunc = int(*)(int);
using FsyncFunc = int(*)(int);
using FcntlFunc = int(*)(int, int, ...);
using FlockFunc = int(*)(int, int);
using LockfFunc = int(*)(int, int, off_t);
using TruncateFunc = int(*)(const char*, off_t);
using FtruncateFunc = int(*)(int, off_t);
using IoctlFunc = int(*)(int, int, ...);
using OpenFunc = int(*)(const char*, int, ...);
using OpenatFunc = int(*)(int, const char*, int, ...);
using PipeFunc = int(*)(int*);
using Pipe2Func = int(*)(int*, int);
using MkfifoFunc = int(*)(const char*, mode_t);
using MkfifoatFunc = int(*)(int, const char*, mode_t);
using ReadFunc = ssize_t(*)(int, void*, size_t);
using PreadFunc = ssize_t(*)(int, void*, size_t, off_t);
using ReadvFunc = ssize_t(*)(int, const struct iovec*, int);
using PreadvFunc = ssize_t(*)(int, const struct iovec*, int, off_t);
using Preadv2Func = ssize_t(*)(int, const struct iovec*, int, off_t, int);
using WriteFunc = ssize_t(*)(int, const void*, size_t);
using PwriteFunc = ssize_t(*)(int, const void*, size_t, off_t);
using WritevFunc = ssize_t(*)(int, const struct iovec*, int);
using PwritevFunc = ssize_t(*)(int, const struct iovec*, int, off_t);
using Pwritev2Func = ssize_t(*)(int, const struct iovec*, int, off_t, int);
using CopyFileRangeFunc = ssize_t(*)(int, off_t*, int, off_t*, size_t, unsigned int);
using SyncFunc = void(*)(void);
using SyncfsFunc = int(*)(int);
using SyncFileRangeFunc = int(*)(int, off_t, off_t, unsigned int);
using VmspliceFunc = ssize_t(*)(int, const struct iovec*, size_t, unsigned int);
using ProcessVmReadvFunc = ssize_t(*)(pid_t, const struct iovec*, unsigned long, const struct iovec*, unsigned long, unsigned long);
using ProcessVmWritevFunc = ssize_t(*)(pid_t, const struct iovec*, unsigned long, const struct iovec*, unsigned long, unsigned long);
using FcloseFunc = int(*)(FILE*);
using FcloseallFunc = int(*)(void);
using FflushFunc = int(*)(FILE*);
using FgetcFunc = int(*)(FILE*);
using FgetsFunc = char*(*)(char*, int, FILE*);
using FputcFunc = int(*)(int, FILE*);
using FputsFunc = int(*)(const char*, FILE*);
using FlockfileFunc = void(*)(FILE*);
using FtrylockfileFunc = int(*)(FILE*);
using FunlockfileFunc = void(*)(FILE*);
using FopenFunc = FILE*(*)(const char*, const char*);
using FreopenFunc = FILE*(*)(const char*, const char*, FILE*);
using FreadFunc = size_t(*)(void*, size_t, size_t, FILE*);
using FwriteFunc = size_t(*)(const void*, size_t, size_t, FILE*);
using GetdelimFunc = ssize_t(*)(char**, size_t*, int, FILE*);
using GetlineFunc = ssize_t(*)(char**, size_t*, FILE*);
using GetcFunc = int(*)(FILE*);
using PutcFunc = int(*)(int, FILE*);
using GetcUnlockedFunc = int(*)(FILE*);
using PutcUnlockedFunc = int(*)(int, FILE*);
using FflushUnlockedFunc = int(*)(FILE*);
using FgetcUnlockedFunc = int(*)(FILE*);
using FputcUnlockedFunc = int(*)(int, FILE*);
using FreadUnlockedFunc = size_t(*)(void*, size_t, size_t, FILE*);
using FwriteUnlockedFunc = size_t(*)(const void*, size_t, size_t, FILE*);
using FgetsUnlockedFunc = char*(*)(char*, int, FILE*);
using FputsUnlockedFunc = int(*)(const char*, FILE*);

struct FileFuncProxy
{
    DupFunc real_dup = nullptr;
    Dup2Func real_dup2 = nullptr;
    Dup3Func real_dup3 = nullptr;
    TeeFunc real_tee = nullptr;
    SpliceFunc real_splice = nullptr;
    FallocateFunc real_fallocate = nullptr;
    FdatasyncFunc real_fdatasync = nullptr;
    FsyncFunc real_fsync = nullptr;
    FcntlFunc real_fcntl = nullptr;
    FlockFunc real_flock = nullptr;
    LockfFunc real_lockf = nullptr;
    TruncateFunc real_truncate = nullptr;
    FtruncateFunc real_ftruncate = nullptr;
    IoctlFunc real_ioctl = nullptr;
    OpenFunc real_open = nullptr;
    OpenatFunc real_openat = nullptr;
    PipeFunc real_pipe = nullptr;
    Pipe2Func real_pipe2 = nullptr;
    MkfifoFunc real_mkfifo = nullptr;
    MkfifoatFunc real_mkfifoat = nullptr;
    ReadFunc real_read = nullptr;
    PreadFunc real_pread = nullptr;
    ReadvFunc real_readv = nullptr;
    PreadvFunc real_preadv = nullptr;
    Preadv2Func real_preadv2 = nullptr;
    WriteFunc real_write = nullptr;
    PwriteFunc real_pwrite = nullptr;
    WritevFunc real_writev = nullptr;
    PwritevFunc real_pwritev = nullptr;
    Pwritev2Func real_pwritev2 = nullptr;
    CopyFileRangeFunc real_copy_file_range = nullptr;
    SyncFunc real_sync = nullptr;
    SyncfsFunc real_syncfs = nullptr;
    SyncFileRangeFunc real_sync_file_range = nullptr;
    VmspliceFunc real_vmsplice = nullptr;
    ProcessVmReadvFunc real_process_vm_readv = nullptr;
    ProcessVmWritevFunc real_process_vm_writev = nullptr;
    FcloseFunc real_fclose = nullptr;
    FcloseallFunc real_fcloseall = nullptr;
    FflushFunc real_fflush = nullptr;
    FgetcFunc real_fgetc = nullptr;
    FgetsFunc real_fgets = nullptr;
    FputcFunc real_fputc = nullptr;
    FputsFunc real_fputs = nullptr;
    FlockfileFunc real_flockfile = nullptr;
    FtrylockfileFunc real_ftrylockfile = nullptr;
    FunlockfileFunc real_funlockfile = nullptr;
    FopenFunc real_fopen = nullptr;
    FreopenFunc real_freopen = nullptr;
    FreadFunc real_fread = nullptr;
    FwriteFunc real_fwrite = nullptr;
    GetdelimFunc real_getdelim = nullptr;
    GetlineFunc real_getline = nullptr;
    GetcFunc real_getc = nullptr;
    PutcFunc real_putc = nullptr;
    GetcUnlockedFunc real_getc_unlocked = nullptr;
    PutcUnlockedFunc real_putc_unlocked = nullptr;
    FflushUnlockedFunc real_fflush_unlocked = nullptr;
    FgetcUnlockedFunc real_fgetc_unlocked = nullptr;
    FputcUnlockedFunc real_fputc_unlocked = nullptr;
    FreadUnlockedFunc real_fread_unlocked = nullptr;
    FwriteUnlockedFunc real_fwrite_unlocked = nullptr;
    FgetsUnlockedFunc real_fgets_unlocked = nullptr;
    FputsUnlockedFunc real_fputs_unlocked = nullptr;

    void loadFunc();
};
