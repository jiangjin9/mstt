/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32> }

struct NodeIn {
    pos: vec2<f32>,
    size: vec2<f32>,
    fillColor: vec4<f32>,
    strokeColor: vec4<f32>,
    strokeWidth: f32,
    isDynamic: f32,
}

struct NodeInBuffer { data: array<NodeIn> }
struct InstanceBuffer { data: array<f32> }
struct Counter { value: atomic<u32> }
struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32 }

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(0) @binding(1) var<storage, read> nodesIn: NodeInBuffer;
@group(0) @binding(2) var<storage, read_write> instances: InstanceBuffer;
@group(0) @binding(3) var<storage, read_write> counter: Counter;
@group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

fn rectIntersectsScreen(pos: vec2<f32>, size: vec2<f32>, _margin: f32) -> bool {
    let p0 = (uniforms.transform * vec3<f32>(pos, 1.0)).xy;
    let p1 = (uniforms.transform * vec3<f32>(pos + size, 1.0)).xy;
    let minp = min(p0, p1);
    let maxp = max(p0, p1);
    let eps = 1.0;
    let screenMin = vec2<f32>(-eps, -eps);
    let screenMax = uniforms.resolution + vec2<f32>(eps, eps);

    let disjoint = (maxp.x <= screenMin.x) || (minp.x >= screenMax.x) || (maxp.y <= screenMin.y) || (minp.y >= screenMax.y);
    return !disjoint;
}

fn maxScaleFrom(m: mat3x3<f32>) -> f32 {
    let a = m[0].x; let b = m[0].y;
    let c = m[1].x; let d = m[1].y;
    let scaleX = max(1e-6, length(vec2<f32>(a, b)));
    let scaleY = max(1e-6, length(vec2<f32>(c, d)));
    return max(scaleX, scaleY);
}

fn rectIntersectsWithStroke(pos: vec2<f32>, size: vec2<f32>, strokeWidthPx: f32) -> bool {
    let s = maxScaleFrom(uniforms.transform);
    let expand = strokeWidthPx / s;
    let posE = pos - vec2<f32>(expand, expand);
    let sizeE = size + vec2<f32>(2.0 * expand, 2.0 * expand);
    return rectIntersectsScreen(posE, sizeE, 0.0);
}

@compute @workgroup_size(WORKGROUP_SIZE)
fn cull(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x;

    let N = args.firstVertex;
    if (i >= N) { return; }
    let n = nodesIn.data[i];

    let visibleFill = rectIntersectsScreen(n.pos, n.size, 0.0);
    let visibleStroke = rectIntersectsWithStroke(n.pos, n.size, n.strokeWidth);
    if (!(visibleFill || visibleStroke)) { return; }

    let base = f32(i) / max(1.0, f32(N));
    let zFill = clamp(base + 1e-4, 0.0, 1.0);
    let zStroke = clamp(base - 1e-4, 0.0, 1.0);

    let idxFill = atomicAdd(&counter.value, 1u);
    let baseF = idxFill * 12u;
    instances.data[baseF + 0u] = n.pos.x;
    instances.data[baseF + 1u] = n.pos.y;
    instances.data[baseF + 2u] = n.size.x;
    instances.data[baseF + 3u] = n.size.y;
    instances.data[baseF + 4u] = n.fillColor.x;
    instances.data[baseF + 5u] = n.fillColor.y;
    instances.data[baseF + 6u] = n.fillColor.z;
    instances.data[baseF + 7u] = n.fillColor.w;
    instances.data[baseF + 8u] = 0.0;
    instances.data[baseF + 9u] = n.isDynamic;
    instances.data[baseF + 10u] = 0.0;
    instances.data[baseF + 11u] = zFill;

    let idxStroke = atomicAdd(&counter.value, 1u);
    let baseS = idxStroke * 12u;
    instances.data[baseS + 0u] = n.pos.x;
    instances.data[baseS + 1u] = n.pos.y;
    instances.data[baseS + 2u] = n.size.x;
    instances.data[baseS + 3u] = n.size.y;
    instances.data[baseS + 4u] = n.strokeColor.x;
    instances.data[baseS + 5u] = n.strokeColor.y;
    instances.data[baseS + 6u] = n.strokeColor.z;
    instances.data[baseS + 7u] = n.strokeColor.w;
    instances.data[baseS + 8u] = n.strokeWidth;
    instances.data[baseS + 9u] = n.isDynamic;
    instances.data[baseS + 10u] = 1.0;
    instances.data[baseS + 11u] = zStroke;
}
