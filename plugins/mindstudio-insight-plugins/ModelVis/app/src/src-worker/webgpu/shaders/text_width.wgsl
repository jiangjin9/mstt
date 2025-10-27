/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Glyph { data: array<f32> }
struct NodeF32 { data: array<f32> }
struct NodeU32 { data: array<u32> }
struct CharPacked { data: array<u32> }
struct Params { nodeCount: u32, charCount: u32, _p0: u32, _p1: u32 }

@group(0) @binding(1) var<storage, read> glyph: Glyph;
@group(0) @binding(2) var<storage, read_write> nodeF32: NodeF32;
@group(0) @binding(3) var<storage, read> nodeU32: NodeU32;
@group(0) @binding(5) var<storage, read> packed: CharPacked;
@group(0) @binding(9) var<storage, read> params: Params;

const FONT_SIZE: f32 = 12.0;

@compute @workgroup_size(WORKGROUP_SIZE)
fn width_pass(@builtin(global_invocation_id) gid: vec3<u32>) {
    let id = gid.x;
    if (id >= params.nodeCount) { return; }
    let baseU = id * 2u;
    let off = nodeU32.data[baseU + 0u];
    let len = nodeU32.data[baseU + 1u];
    var total: f32 = 0.0;
    for (var k: u32 = 0u; k < len; k = k + 1u) {
        let code = packed.data[(off + k) * 2u] & 127u;
        let gbase = code * 10u;
        let adv = glyph.data[gbase + 0u];
        total = total + adv * FONT_SIZE;
    }
    nodeF32.data[id * 8u + 6u] = total;
}
