#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

layout(location = 0) in vec2 aInstancePos;
layout(location = 1) in vec2 aInstanceSize;
layout(location = 2) in vec4 aInstanceColor;
layout(location = 3) in float aStrokeWidthPx;
layout(location = 4) in float aDashLenPx;
layout(location = 5) in float aGapLenPx;
layout(location = 6) in float aMode;
layout(location = 7) in float aIsDynamic;
layout(location = 8) in float aZKey;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec4 vColor;
out vec2 vLocal;
out vec2 vSize;
out float vStrokeWidthPx;
out float vDashLenPx;
out float vGapLenPx;
out float vMode;
out float vIsDynamic;

const vec2 quadVertices[6] = vec2[6](
    vec2(0.0, 0.0),
    vec2(1.0, 0.0),
    vec2(1.0, 1.0),
    vec2(0.0, 0.0),
    vec2(1.0, 1.0),
    vec2(0.0, 1.0)
);

void main() {
    vec2 vertex = quadVertices[gl_VertexID];
    vec2 worldPos = aInstancePos + vertex * aInstanceSize;
    vec2 transformed = worldPos * uScale + uTranslate;
    vec2 clipPos = (transformed / uResolution) * 2.0 - 1.0;
    gl_Position = vec4(clipPos.x, -clipPos.y, aZKey, 1.0);
    vColor = aInstanceColor;
    vLocal = vertex;
    vSize = aInstanceSize;
    vStrokeWidthPx = max(aStrokeWidthPx * uScale.x * 0.5, 1.0);
    vDashLenPx = aDashLenPx;
    vGapLenPx = aGapLenPx;
    vMode = aMode;
    vIsDynamic = aIsDynamic;
}
