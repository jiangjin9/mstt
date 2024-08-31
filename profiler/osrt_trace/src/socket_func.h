#pragma once

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <poll.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <sys/epoll.h>
#include <sys/select.h>

using SocketFunc = int(*)(int, int, int);
using SocketpairFunc = int(*)(int, int, int, int* sv);
using EpollCtlFunc = int(*)(int, int, int, struct epoll_event*);
using EpollWaitFunc = int(*)(int, struct epoll_event*, int, int);
using EpollPwaitFunc = int(*)(int, struct epoll_event*, int, int, const sigset_t*);
using SelectFunc = int(*)(int, fd_set*, fd_set*, fd_set*, struct timeval*);
using ListenFunc = int(*)(int, int);
using AcceptFunc = int(*)(int, struct sockaddr*, socklen_t*);
using Accept4Func = int(*)(int, struct sockaddr*, socklen_t*, int);
using BindFunc = int(*)(int, const struct sockaddr*, socklen_t);
using PollFunc = int(*)(struct pollfd*, nfds_t, int);
using PpollFunc = int(*)(struct pollfd*, nfds_t, const struct timespec*, const sigset_t*);
using SendFunc = ssize_t(*)(int, const void*, size_t, int);
using SendtoFunc = ssize_t(*)(int, const void*, size_t, int, const struct sockaddr*, socklen_t);
using SendmsgFunc = ssize_t(*)(int, const struct msghdr*, int);
using SendmmsgFunc = int(*)(int, struct mmsghdr*, unsigned int, int);
using SendfileFunc = ssize_t(*)(int, int, off_t*, size_t);
using RecvFunc = ssize_t(*)(int, void*, size_t, int);
using RecvfromFunc = ssize_t(*)(int, void*, size_t, int, struct sockaddr*, socklen_t*);
using RecvmsgFunc = ssize_t(*)(int, struct msghdr*, int);
using RecvmmsgFunc = int(*)(int, struct mmsghdr*, unsigned int, int, struct timespec*);

struct SocketFuncProxy
{
    SocketFunc real_socket = nullptr;
    SocketpairFunc real_socketpair = nullptr;
    EpollCtlFunc real_epoll_ctl = nullptr;
    EpollWaitFunc real_epoll_wait = nullptr;
    EpollPwaitFunc real_epoll_pwait = nullptr;
    SelectFunc real_select = nullptr;
    ListenFunc real_listen = nullptr;
    AcceptFunc real_accept = nullptr;
    Accept4Func real_accept4 = nullptr;
    BindFunc real_bind = nullptr;
    PollFunc real_poll = nullptr;
    PpollFunc real_ppoll = nullptr;
    SendFunc real_send = nullptr;
    SendtoFunc real_sendto = nullptr;
    SendmsgFunc real_sendmsg = nullptr;
    SendmmsgFunc real_sendmmsg = nullptr;
    SendfileFunc real_sendfile = nullptr;
    RecvFunc real_recv = nullptr;
    RecvfromFunc real_recvfrom = nullptr;
    RecvmsgFunc real_recvmsg = nullptr;
    RecvmmsgFunc real_recvmmsg = nullptr;

    void loadFunc();
};
