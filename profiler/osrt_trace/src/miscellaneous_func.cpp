#include "miscellaneous_func.h"

#include "osrt_trace.h"

void MiscellaneousFuncProxy::loadFunc()
{
    LOAD_FUNC(kill, KillFunc);
    LOAD_FUNC(killpg, KillpgFunc);
}

int kill(pid_t pid, int sig)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.miscellaneous_func.real_kill(pid, sig);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}

int killpg(int pgrp, int sig)
{
    global_osrt_func.loadFunc();
    uint64_t start_time = nsec_now();
    auto ret = global_osrt_func.miscellaneous_func.real_killpg(pgrp, sig);
    global_osrt_func.recordFunc(start_time, nsec_now() - start_time, __FUNCTION__);
    return ret;
}
