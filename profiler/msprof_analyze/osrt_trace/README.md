# MSOSRT Trace系统库函数耗时检测

OSRT（OS runtime libraries trace）是根据Linux操作系统运行时库采集用户层库函数API的调用信息。MSOSRT（MindStudio OSRT）则是采集Linux C库函数和POSIX线程（pthread）库中典型的高耗时接口，即可能阻塞用户进程的函数（如read、ioctl，pthread_mutex_lock等），统计其耗时信息，帮助用户分析进程阻塞的原因。

## 使用方法

1. 约束条件：仅支持Linux系统，拥有g++编译环境和glibc、pthread等标准库。
2. 将mstt代码仓下载到本地，进入到profiler/msprof_analyze/osrt_trace目录，执行`bash build.sh`，生成`libmsosrt_trace.so`。
3. 执行`export LD_PRELOAD=./libmsosrt_trace.so:$LD_PRELOAD`，将`libmsosrt_trace.so`加入到LD_PRELOAD环境变量中。
4. 设置检测阈值和导出方式（实时打印或导出文件，二选一）的环境变量：

   ```bash
   # 检测阈值，正整数，只统计超过阈值的库函数，单位：ns，默认为10000000
   export MSOSRT_TRACE_THRESHOLD=10000000
   # 实时打印，正整数，设置为1表示实时打印检测结果，不落盘，默认为0
   export MSOSRT_REALTIME_PRINT=1
   # 导出文件，字符串，设置检测结果导出的目录，默认为当前目录
   export MSOSRT_EXPORT_PATH="./osrt_trace_result"
   ```

5. 执行用户进程，如`python main.py`

6. 若用户选择实时打印的方式，用户进程执行过程中，会实时打印检测结果，如：

   ```bash
   Pid: 2328177, Tid: 2328280, Function: pthread_cond_wait, StartTime: 1725398310787080000, Duration: 3088062410
   Pid: 2328177, Tid: 2328282, Function: pthread_cond_wait, StartTime: 1725398310787170000, Duration: 3087994240
   Pid: 2328177, Tid: 2328480, Function: read, StartTime: 1725398318916180000, Duration: 100509970
   Pid: 2328177, Tid: 2328440, Function: ioctl, StartTime: 1725398319218640000, Duration: 512040720
   Pid: 2328177, Tid: 2328177, Function: free, StartTime: 1725398330504550000, Duration: 56386880
   ```

7. 若用户选择导出文件的方式，用户进程执行结束后，在MSOSRT_EXPORT_PATH路径下会生成检测结果，生成结果文件：msosrt_trace\_{进程号}\_{进程名}.csv，如`msosrt_trace_2328177_python3.csv`，文件内容包含pid、tid、函数名、开始执行时间和耗时等信息，如下所示：

   |     Pid |     Tid |          Function |       StartTime(ns) | Duration(ns) |
   | ------: | ------: | ----------------: | ------------------: | -----------: |
   | 2328177 | 2328280 | pthread_cond_wait | 1725398310787080000 |   3088062410 |
   | 2328177 | 2328282 | pthread_cond_wait | 1725398310787170000 |   3087994240 |
   | 2328177 | 2328480 |              read | 1725398318916180000 |    100509970 |
   | 2328177 | 2328440 |             ioctl | 1725398319218640000 |    512040720 |
   | 2328177 | 2328177 |              free | 1725398330504550000 |     56386880 |

## 检测接口

MSOSRT支持检测如下操作系统库函数：

- 内存操作

  ```c
  malloc
  realloc
  free
  mmap
  munmap
  mremap
  msync
  mprotect
  brk
  ```

- 文件操作

  ```c
  dup
  dup2
  dup3
  tee
  splice
  fallocate
  fdatasync
  fsync
  fcntl
  flock
  lockf
  truncate
  ftruncate
  ioctl
  open
  openat
  pipe
  pipe2
  mkfifo
  mkfifoat
  read
  pread
  readv
  preadv
  preadv2
  write
  pwrite
  writev
  pwritev
  pwritev2
  copy_file_range
  sync
  syncfs
  sync_file_range
  vmsplice
  process_vm_readv
  process_vm_writev
  fclose
  fcloseall
  fflush
  fgetc
  fgets
  fputc
  fputs
  flockfile
  ftrylockfile
  funlockfile
  fopen
  freopen
  fread
  fwrite
  getdelim
  getline
  getc
  putc
  getc_unlocked
  putc_unlocked
  fflush_unlocked
  fgetc_unlocked
  fputc_unlocked
  fread_unlocked
  fwrite_unlocked
  fgets_unlocked
  fputs_unlocked
  ```

- 网络操作

  ```c
  socket
  socketpair
  epoll_ctl
  epoll_wait
  epoll_pwait
  select
  listen
  accept
  accept4
  bind
  poll
  ppoll
  send
  sendto
  sendmsg
  sendmmsg
  sendfile
  recv
  recvfrom
  recvmsg
  recvmmsg
  ```

- 线程操作

  ```c
  pthread_mutex_lock
  pthread_mutex_timedlock
  pthread_cond_signal
  pthread_cond_broadcast
  pthread_cond_wait
  pthread_cond_timedwait
  pthread_rwlock_rdlock
  pthread_rwlock_timedrdlock
  pthread_rwlock_wrlock
  pthread_rwlock_timedwrlock
  ```