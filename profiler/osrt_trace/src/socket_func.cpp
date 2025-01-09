#include "socket_func.h"

#include "msosrt_trace.h"

void SocketFuncProxy::loadFunc()
{
    LOAD_FUNC(socket, SocketFunc);
    LOAD_FUNC(socketpair, SocketpairFunc);
    LOAD_FUNC(epoll_ctl, EpollCtlFunc);
    LOAD_FUNC(epoll_wait, EpollWaitFunc);
    LOAD_FUNC(epoll_pwait, EpollPwaitFunc);
    LOAD_FUNC(select, SelectFunc);
    LOAD_FUNC(listen, ListenFunc);
    LOAD_FUNC(accept, AcceptFunc);
    LOAD_FUNC(accept4, Accept4Func);
    LOAD_FUNC(bind, BindFunc);
    LOAD_FUNC(poll, PollFunc);
    LOAD_FUNC(ppoll, PpollFunc);
    LOAD_FUNC(send, SendFunc);
    LOAD_FUNC(sendto, SendtoFunc);
    LOAD_FUNC(sendmsg, SendmsgFunc);
    LOAD_FUNC(sendmmsg, SendmmsgFunc);
    LOAD_FUNC(sendfile, SendfileFunc);
    LOAD_FUNC(recv, RecvFunc);
    LOAD_FUNC(recvfrom, RecvfromFunc);
    LOAD_FUNC(recvmsg, RecvmsgFunc);
    LOAD_FUNC(recvmmsg, RecvmmsgFunc);
}

int socket(int domain, int type, int protocol)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_socket(domain, type, protocol);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int socketpair(int domain, int type, int protocol, int sv[2])
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_socketpair(domain, type, protocol, sv);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int epoll_ctl(int epfd, int op, int fd, struct epoll_event* event)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_epoll_ctl(epfd, op, fd, event);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int epoll_wait(int epfd, struct epoll_event* events, int maxevents, int timeout)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_epoll_wait(epfd, events, maxevents, timeout);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int epoll_pwait(int epfd, struct epoll_event* events, int maxevents, int timeout, const sigset_t* sigmask)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_epoll_pwait(epfd, events, maxevents, timeout, sigmask);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, struct timeval* timeout)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_select(nfds, readfds, writefds, exceptfds, timeout);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int listen(int sockfd, int backlog)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_listen(sockfd, backlog);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int accept(int sockfd, struct sockaddr* addr, socklen_t* addrlen)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_accept(sockfd, addr, addrlen);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int accept4(int sockfd, struct sockaddr* addr, socklen_t* addrlen, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_accept4(sockfd, addr, addrlen, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int bind(int sockfd, const struct sockaddr* addr, socklen_t addrlen)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_bind(sockfd, addr, addrlen);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int poll(struct pollfd* fds, nfds_t nfds, int timeout)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_poll(fds, nfds, timeout);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int ppoll(struct pollfd* fds, nfds_t nfds, const struct timespec* tmo_p, const sigset_t* sigmask)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_ppoll(fds, nfds, tmo_p, sigmask);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t send(int sockfd, const void* buf, size_t len, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_send(sockfd, buf, len, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t sendto(int sockfd, const void* buf, size_t len, int flags, const struct sockaddr* dest_addr, socklen_t addrlen)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_sendto(sockfd, buf, len, flags, dest_addr, addrlen);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t sendmsg(int sockfd, const struct msghdr* msg, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_sendmsg(sockfd, msg, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int sendmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_sendmmsg(sockfd, msgvec, vlen, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t sendfile(int out_fd, int in_fd, off_t* offset, size_t count)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_sendfile(out_fd, in_fd, offset, count);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t recv(int sockfd, void* buf, size_t len, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_recv(sockfd, buf, len, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t recvfrom(int sockfd, void* buf, size_t len, int flags, struct sockaddr* src_addr, socklen_t* addrlen)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_recvfrom(sockfd, buf, len, flags, src_addr, addrlen);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

ssize_t recvmsg(int sockfd, struct msghdr* msg, int flags)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_recvmsg(sockfd, msg, flags);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int recvmmsg(int sockfd, struct mmsghdr* msgvec, unsigned int vlen, int flags, struct timespec* timeout)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.socket_func.real_recvmmsg(sockfd, msgvec, vlen, flags, timeout);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}
