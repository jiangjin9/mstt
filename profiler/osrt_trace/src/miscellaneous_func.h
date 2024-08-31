#pragma once

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <time.h>
#include <unistd.h>

using KillFunc = int(*)(pid_t, int);
using KillpgFunc = int(*)(int, int);

struct MiscellaneousFuncProxy
{
    KillFunc real_kill = nullptr;
    KillpgFunc real_killpg = nullptr;

    void loadFunc();
};
