/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32> }

struct VSOut {
    @builtin(position) position: vec4<f32>,
    @location(0) color: vec4<f32>,
    @location(1) distToEdge: f32,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;

fn cubicBezier(t: f32, p0: vec2<f32>, c1: vec2<f32>, c2: vec2<f32>, p1: vec2<f32>) -> vec2<f32> {
    let u = 1.0 - t;
    let t2 = t * t;
    let u2 = u * u;
    let u3 = u2 * u;
    let t3 = t2 * t;
    return u3 * p0 + 3.0 * u2 * t * c1 + 3.0 * u * t2 * c2 + t3 * p1;
}

fn bezierDerivative(t: f32, p0: vec2<f32>, c1: vec2<f32>, c2: vec2<f32>, p1: vec2<f32>) -> vec2<f32> {
    let u = 1.0 - t;
    let u2 = u * u;
    let t2 = t * t;
    return 3.0 * (u2 * (c1 - p0) + 2.0 * u * t * (c2 - c1) + t2 * (p1 - c2));
}

@vertex
fn vs_main(
    @builtin(vertex_index) vid: u32,
    @location(0) p0: vec2<f32>,
    @location(1) c1: vec2<f32>,
    @location(2) c2: vec2<f32>,
    @location(3) p1: vec2<f32>,
    @location(4) inColor: vec4<f32>,
    @location(5) width: f32,
    @location(6) kind: f32,
) -> VSOut {
    var finalPos: vec2<f32>;
    var dist: f32;

    if (kind < 0.5) {
        let numSegments = 64.0;
        let vertexInPair = vid % 2u;
        let segmentIdx = vid / 2u;
        let t = f32(segmentIdx) / (numSegments - 1.0);

        let pos = cubicBezier(t, p0, c1, c2, p1);
        let tangent = bezierDerivative(t, p0, c1, c2, p1);
        let tangentLength = length(tangent);
        let safeTangent = select(tangent, vec2<f32>(1.0, 0.0), tangentLength < 1e-5);
        let normal = normalize(vec2<f32>(-safeTangent.y, safeTangent.x));

        let posScreen = (uniforms.transform * vec3<f32>(pos, 1.0)).xy;
        let offset = normal * width * 0.5;

        if (vertexInPair == 0u) {
            finalPos = posScreen + offset;
            dist = 1.0;
        } else {
            finalPos = posScreen - offset;
            dist = -1.0;
        }
    } else {
        let finalDir = normalize(p1 - c2);
        let finalNormal = vec2f(-finalDir.y, finalDir.x);
        let arrowAngle = 30.0 * 3.1415926535 / 180.0;
        let arrowLength = width * 6.0;

        let wing1Dir = normalize((cos(arrowAngle) * finalDir) + (sin(arrowAngle) * finalNormal));
        let wing2Dir = normalize((cos(arrowAngle) * finalDir) - (sin(arrowAngle) * finalNormal));
        let posScreen = (uniforms.transform * vec3<f32>(p1, 1.0)).xy;

        // 使用 0~5 的 vertex_index 绘制两个三角形：(0,1,2) 和 (2,1,3)
        switch (vid) {
            case 0u: { finalPos = posScreen; break; }
            case 1u: { finalPos = posScreen - arrowLength * wing1Dir; break; }
            case 2u: { finalPos = posScreen - arrowLength * wing2Dir; break; }
            case 3u: { finalPos = posScreen - arrowLength * wing1Dir; break; }
            case 4u: { finalPos = posScreen; break; }
            case 5u: { finalPos = posScreen - arrowLength * wing2Dir; break; }
            default: { finalPos = posScreen; }
        }
    }

    let clip_pos = (finalPos / uniforms.resolution) * 2.0 - 1.0;

    var out: VSOut;
    out.position = vec4<f32>(clip_pos.x, -clip_pos.y, 0.0, 1.0);
    out.color = inColor;
    out.distToEdge = dist;
    return out;
}

@fragment
fn fs_main(in: VSOut) -> @location(0) vec4<f32> {
    return in.color;
}
