/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Counter { value: atomic<u32> }
struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32 }

@group(0) @binding(3) var<storage, read_write> counter: Counter;
@group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

@compute @workgroup_size(1)
fn set_args() {
    let count = atomicLoad(&counter.value);
    args.vertexCount = 128u;
    args.instanceCount = count;
    args.firstVertex = 0u;
    args.firstInstance = 0u;
}
