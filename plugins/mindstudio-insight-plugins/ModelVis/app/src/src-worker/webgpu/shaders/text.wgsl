/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

struct Uniforms { transform: mat3x3f, viewport: vec2f, time: f32, pad: f32 }

struct VSOut {
    @builtin(position) position: vec4f,
    @location(0) uv: vec2f,
    @location(1) color: vec4f,
    @location(2) scale: f32,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(1) @binding(0) var atlasSampler: sampler;
@group(1) @binding(1) var atlasTexture: texture_2d<f32>;

@vertex
fn vs_main(
    @builtin(vertex_index) vid: u32,
    @location(0) pos: vec2f,
    @location(1) size: vec2f,
    @location(2) uvRect: vec4f,
    @location(3) color: vec4f,
) -> VSOut {
    var out: VSOut;

    let corner = array<vec2f, 6>(
        vec2f(0.0, 0.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0),
        vec2f(0.0, 0.0), vec2f(1.0, 1.0), vec2f(0.0, 1.0)
    );
    var uvCorner = array<vec2f, 6>(
        vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.y), vec2f(uvRect.z, uvRect.w),
        vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.w), vec2f(uvRect.x, uvRect.w)
    );


    let idx: u32 = vid % 6u;
    let local = corner[idx] * size + pos;
    let transformed = uniforms.transform * vec3f(local, 1.0);
    let clip_pos = (transformed.xy / uniforms.viewport) * 2.0 - 1.0;

    out.position = vec4f(clip_pos.x, -clip_pos.y, 0.0, 1.0);
    out.uv = uvCorner[idx];
    out.color = color;
    out.scale = max(
        length(vec2<f32>(uniforms.transform[0].x, uniforms.transform[0].y)),
        length(vec2<f32>(uniforms.transform[1].x, uniforms.transform[1].y))
    );
    return out;
}

@fragment
fn fs_main(in: VSOut) -> @location(0) vec4f {
    let msdf = textureSample(atlasTexture, atlasSampler, in.uv).rgb;
    let sigDist = median(msdf.r, msdf.g, msdf.b);
    let d = sigDist - 0.5;
    let adaptiveW = max(fwidth(sigDist), 0.001);

    var w: f32 = adaptiveW;
    if (in.scale > 1.4) {
        w = adaptiveW;
    } else if (in.scale > 1.2) {
        w = in.scale * 0.3;
    } else if (in.scale > 1.0) {
        w = in.scale * 0.6;
    } else if (in.scale > 0.88) {
        w = in.scale * 0.7;
    } else if (in.scale > 0.8) {
        w = in.scale * 0.9;
    } else if (in.scale > 0.7) {
        w = in.scale * 1.0;
    } else {
        w = in.scale * 1.3;
    }
    let alpha = smoothstep(-w, w, d);

    return vec4f(in.color.rgb, in.color.a * alpha);
}

fn median(a: f32, b: f32, c: f32) -> f32 {
    return max(min(a,b), min(max(a,b),c));
}
