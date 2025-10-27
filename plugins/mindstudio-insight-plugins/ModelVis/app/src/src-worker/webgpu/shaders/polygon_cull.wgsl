/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32> }

struct PolygonInBuffer { data: array<f32> }

struct InstanceBuffer { data: array<f32> }

struct Counter { value: atomic<u32> }

struct IndirectArgs {
    vertexCount: u32,
    instanceCount: u32,
    firstVertex: u32,
    firstInstance: u32,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(0) @binding(1) var<storage, read> polygonIn: PolygonInBuffer;
@group(0) @binding(2) var<storage, read_write> instances: InstanceBuffer;
@group(0) @binding(3) var<storage, read_write> counter: Counter;
@group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

fn maxScaleFrom(m: mat3x3<f32>) -> f32 {
    let a = m[0].x;
    let b = m[0].y;
    let c = m[1].x;
    let d = m[1].y;
    let scaleX = max(1e-6, length(vec2<f32>(a, b)));
    let scaleY = max(1e-6, length(vec2<f32>(c, d)));
    return max(scaleX, scaleY);
}

fn lineIntersectsScreen(p0: vec2<f32>, p1: vec2<f32>, expandPx: f32) -> bool {
    let minScreen = (uniforms.transform * vec3<f32>(p0, 1.0)).xy;
    let maxScreen = (uniforms.transform * vec3<f32>(p1, 1.0)).xy;
    let minp = min(minScreen, maxScreen);
    let maxp = max(minScreen, maxScreen);
    let eps = expandPx + 1.0;
    let screenMin = vec2<f32>(- eps, - eps);
    let screenMax = uniforms.resolution + vec2<f32>(eps, eps);
    let disjoint = (maxp.x <= screenMin.x) || (minp.x >= screenMax.x) || (maxp.y <= screenMin.y) || (minp.y >= screenMax.y);
    return !disjoint;
}

@compute @workgroup_size(WORKGROUP_SIZE)
fn cull(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x;
    let N = args.firstVertex;
    if (i >= N) { return; }

    let baseIn = i * 10u;
    let p0 = vec2<f32>(polygonIn.data[baseIn + 0u], polygonIn.data[baseIn + 1u]);
    let p1 = vec2<f32>(polygonIn.data[baseIn + 2u], polygonIn.data[baseIn + 3u]);
    let col = vec4<f32>(polygonIn.data[baseIn + 4u], polygonIn.data[baseIn + 5u], polygonIn.data[baseIn + 6u], polygonIn.data[baseIn + 7u]);
    let widthWorld = polygonIn.data[baseIn + 8u];
    let lineType = polygonIn.data[baseIn + 9u];

    let s = maxScaleFrom(uniforms.transform);
    let widthPx = clamp(widthWorld * s, 0.5, 64.0);

    if (!lineIntersectsScreen(p0, p1, widthPx)) { return; }

    let idx = atomicAdd(&counter.value, 1u);
    let base = idx * 10u;
    instances.data[base + 0u] = p0.x;
    instances.data[base + 1u] = p0.y;
    instances.data[base + 2u] = p1.x;
    instances.data[base + 3u] = p1.y;
    instances.data[base + 4u] = col.x;
    instances.data[base + 5u] = col.y;
    instances.data[base + 6u] = col.z;
    instances.data[base + 7u] = col.w;
    instances.data[base + 8u] = widthPx;
    instances.data[base + 9u] = lineType;
}