#include "kernel_operator.h"
#include "acl/acl.h"
using namespace AscendC;

extern "C" __global__ __aicore__ void memory_unused_kernel(__gm__ uint8_t *gm) {
    *gm = 1;
}

extern "C" void memory_unused_kernel_do(uint32_t blockDim, void *l2ctrl, void *stream, uint8_t *gm)
{
    memory_unused_kernel<<<blockDim, l2ctrl, stream>>>(gm);
}
