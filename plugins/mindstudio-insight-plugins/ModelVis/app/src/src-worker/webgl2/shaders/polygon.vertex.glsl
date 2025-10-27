#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

layout(location = 0) in vec2 aP0;
layout(location = 1) in vec2 aP1;
layout(location = 2) in vec4 aColor;
layout(location = 3) in float aWidth;
layout(location = 4) in float aLineType;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec4 vColor;
out float vLineType;
out float vDist;
out float vLength;


const vec2 quadVertices[6] = vec2[6](
    vec2(0.0, 0.0),
    vec2(1.0, 0.0),
    vec2(1.0, 1.0),
    vec2(0.0, 0.0),
    vec2(1.0, 1.0),
    vec2(0.0, 1.0)
);

void main() {
    vec2 p0s = aP0 * uScale +  uTranslate;
    vec2 p1s = aP1 * uScale +  uTranslate;
    vec2 dir = p1s - p0s;
    float len = max(length(dir), 1e-6);
    vec2 n = dir / len;
    // width 已经是像素宽度
    float widthPx = max(aWidth, 0.5);
    vec2 perpS = vec2(- n.y, n.x) * (widthPx * 0.5);

    // 端点向前后各延长，减小分段之间的缝隙
    float extend = widthPx / 2.0;
    // 约等于线宽
    vec2 p0e = p0s - n * extend;
    vec2 p1e = p1s + n * extend;

    vec2 posS;
    int idx = gl_VertexID % 6;
    float dist = 0.0;

    switch (idx) {
        case 0: { posS = p0e + perpS; dist = 0.0; break; }
        case 1: { posS = p0e - perpS; dist = 0.0; break; }
        case 2: { posS = p1e + perpS; dist = 1.0; break; }
        case 3: { posS = p0e - perpS; dist = 0.0; break; }
        case 4: { posS = p1e - perpS; dist = 1.0; break; }
        default : { posS = p1e + perpS; dist = 1.0; break; }
    }
    
    vec2 clipPos = (posS / uResolution) * 2.0 - 1.0;
    gl_Position = vec4(clipPos.x, -clipPos.y, 0.0, 1.0);
    vColor = aColor;
    vLineType = aLineType;
    vDist = dist;
    vLength = len;
}
