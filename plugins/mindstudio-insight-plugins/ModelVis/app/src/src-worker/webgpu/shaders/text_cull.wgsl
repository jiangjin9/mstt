/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32> }
struct Glyph { data: array<f32> }
struct NodeF32 { data: array<f32> }
struct NodeU32 { data: array<u32> }
struct CharPacked { data: array<u32> }
struct OutChars { data: array<f32> }
struct Counter { value: atomic<u32> }
struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32 }
struct Params { nodeCount: u32, charCount: u32, _p0: u32, _p1: u32 }

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(0) @binding(1) var<storage, read> glyph: Glyph;
@group(0) @binding(2) var<storage, read> nodeF32: NodeF32;
@group(0) @binding(3) var<storage, read> nodeU32: NodeU32;
@group(0) @binding(5) var<storage, read> packed: CharPacked;
@group(0) @binding(7) var<storage, read_write> outChars: OutChars;
@group(0) @binding(8) var<storage, read_write> counter: Counter;
@group(0) @binding(9) var<storage, read> params: Params;

const FONT_SIZE: f32 = 12.0;

fn rectIntersectsScreen(p: vec2<f32>, s: vec2<f32>) -> bool {
    let a = (uniforms.transform * vec3<f32>(p, 1.0)).xy;
    let b = (uniforms.transform * vec3<f32>(p + s, 1.0)).xy;
    let mn = min(a, b);
    let mx = max(a, b);
    let eps = 1.0;
    let screenMin = vec2<f32>(-eps, -eps);
    let screenMax = uniforms.resolution + vec2<f32>(eps, eps);
    let disjoint = (mx.x <= screenMin.x) || (mn.x >= screenMax.x) || (mx.y <= screenMin.y) || (mn.y >= screenMax.y);
    return !disjoint;
}

@compute @workgroup_size(WORKGROUP_SIZE)
fn layout_cull(@builtin(global_invocation_id) gid: vec3<u32>) {
    let j = gid.x;
    if (j >= params.charCount) { return; }
    let nid = packed.data[j * 2u + 1u];
    let baseU = nid * 2u;
    let off = nodeU32.data[baseU + 0u];
    let len = nodeU32.data[baseU + 1u];

    let local = j - off;
    let code = packed.data[j * 2u] & 127u;
    let gbase = code * 10u;
    let adv = glyph.data[gbase + 0u];
    let bearingX = glyph.data[gbase + 1u];
    let bearingY = glyph.data[gbase + 2u];
    let gw = glyph.data[gbase + 3u] * FONT_SIZE;
    let gh = glyph.data[gbase + 4u] * FONT_SIZE;
    let u0 = glyph.data[gbase + 5u];
    let v0 = glyph.data[gbase + 6u];
    let u1 = glyph.data[gbase + 7u];
    let v1 = glyph.data[gbase + 8u];

    var pen: f32 = 0.0;
    for (var k: u32 = 0u; k < local; k = k + 1u) {
        let codeK = packed.data[(off + k) * 2u] & 127u;
        let gk = codeK * 10u;
        pen = pen + glyph.data[gk + 0u] * FONT_SIZE;
    }
    let widthTotal = nodeF32.data[nid * 8u + 6u];
    let cx = nodeF32.data[nid * 8u + 0u];
    let cy = nodeF32.data[nid * 8u + 1u];
    let r = nodeF32.data[nid * 8u + 2u];
    let g = nodeF32.data[nid * 8u + 3u];
    let b = nodeF32.data[nid * 8u + 4u];
    let a = nodeF32.data[nid * 8u + 5u];
    let x = cx - widthTotal * 0.5 + pen + bearingX * FONT_SIZE;
    let y = cy + 0.15 * FONT_SIZE + bearingY * FONT_SIZE;
    let pos = vec2<f32>(x, y);
    let size = vec2<f32>(gw, gh);
    if (!rectIntersectsScreen(pos, size)) { return; }
    let idx = atomicAdd(&counter.value, 1u);
    let o = idx * 12u;
    outChars.data[o + 0u] = pos.x;
    outChars.data[o + 1u] = pos.y;
    outChars.data[o + 2u] = size.x;
    outChars.data[o + 3u] = size.y;
    outChars.data[o + 4u] = u0;
    outChars.data[o + 5u] = v0;
    outChars.data[o + 6u] = u1;
    outChars.data[o + 7u] = v1;
    outChars.data[o + 8u] = r;
    outChars.data[o + 9u] = g;
    outChars.data[o + 10u] = b;
    outChars.data[o + 11u] = a;
}
