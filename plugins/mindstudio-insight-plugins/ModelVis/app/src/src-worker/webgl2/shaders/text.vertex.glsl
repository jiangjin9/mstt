#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

layout(location = 0) in vec2 aPos;
layout(location = 1) in vec2 aSize;
layout(location = 2) in vec4 aUVRect;
layout(location = 3) in vec4 aColor;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec2 vUV;
out vec4 vColor;

const vec2 corner[6] = vec2[6](
    vec2(0.0, 0.0), vec2(1.0, 0.0), vec2(1.0, 1.0),
    vec2(0.0, 0.0), vec2(1.0, 1.0), vec2(0.0, 1.0)
);

vec2 uvCorner[6] = vec2[6](
    vec2(0.0, 0.0), vec2(0.0, 0.0), vec2(0.0, 0.0),
    vec2(0.0, 0.0), vec2(0.0, 0.0), vec2(0.0, 0.0)
);

void main() {
    uvCorner[0] = vec2(aUVRect.x, aUVRect.y);
    uvCorner[1] = vec2(aUVRect.z, aUVRect.y);
    uvCorner[2] = vec2(aUVRect.z, aUVRect.w);
    uvCorner[3] = vec2(aUVRect.x, aUVRect.y);
    uvCorner[4] = vec2(aUVRect.z, aUVRect.w);
    uvCorner[5] = vec2(aUVRect.x, aUVRect.w);

    int idx = gl_VertexID % 6;
    vec2 local = corner[idx] * aSize + aPos;
    vec2 transformed = local * uScale + uTranslate;
    vec2 clipPos = (transformed / uResolution) * 2.0 - 1.0;

    gl_Position = vec4(clipPos.x, -clipPos.y, 0.0, 1.0);
    vUV = uvCorner[idx];
    vColor = aColor;
}
