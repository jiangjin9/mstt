#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

layout(location = 0) in vec2 aP0;
layout(location = 1) in vec2 aC1;
layout(location = 2) in vec2 aC2;
layout(location = 3) in vec2 aP1;
layout(location = 4) in vec4 aColor;
layout(location = 5) in float aWidth;
layout(location = 6) in float aKind;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec4 vColor;
out float vDistToEdge;

vec2 cubicBezier(float t, vec2 p0, vec2 c1, vec2 c2, vec2 p1) {
    float u = 1.0 - t;
    float t2 = t * t;
    float u2 = u * u;
    float u3 = u2 * u;
    float t3 = t2 * t;
    return u3 * p0 + 3.0 * u2 * t * c1 + 3.0 * u * t2 * c2 + t3 * p1;
}

vec2 bezierDerivative(float t, vec2 p0, vec2 c1, vec2 c2, vec2 p1) {
    float u = 1.0 - t;
    float u2 = u * u;
    float t2 = t * t;
    return 3.0 * (u2 * (c1 - p0) + 2.0 * u * t * (c2 - c1) + t2 * (p1 - c2));
}

void main() {
    vec2 finalPos;
    float dist;
    int vid = gl_VertexID;

    if (aKind < 0.5) {
        float numSegments = 64.0;
        int vertexInPair = vid % 2;
        int segmentIdx = vid / 2;
        float t = float(segmentIdx) / (numSegments - 1.0);

        vec2 pos = cubicBezier(t, aP0, aC1, aC2, aP1);
        vec2 tangent = bezierDerivative(t, aP0, aC1, aC2, aP1);
        float tangentLength = length(tangent);
        vec2 safeTangent = tangentLength < 1e-5 ? vec2(1.0, 0.0) : tangent;
        vec2 normal = normalize(vec2(-safeTangent.y, safeTangent.x));

        vec2 posScreen = pos * uScale + uTranslate;
        vec2 offset = normal * aWidth * 0.5;

        if (vertexInPair == 0) {
            finalPos = posScreen + offset;
            dist = 1.0;
        } else {
            finalPos = posScreen - offset;
            dist = -1.0;
        }
    } else {
        vec2 finalDir = normalize(aP1 - aC2);
        vec2 finalNormal = vec2(-finalDir.y, finalDir.x);
        float arrowAngle = 30.0 * 3.1415926535 / 180.0;
        float arrowLength = aWidth * 6.0;

        vec2 wing1Dir = normalize(cos(arrowAngle) * finalDir + sin(arrowAngle) * finalNormal);
        vec2 wing2Dir = normalize(cos(arrowAngle) * finalDir - sin(arrowAngle) * finalNormal);
        vec2 posScreen =  aP1 * uScale + uTranslate;

        // 使用 0~5 的 vertex_index 绘制两个三角形：(0,1,2) 和 (3,4,5)
        switch (vid) {
            case 0: { finalPos = posScreen; break; }
            case 1: { finalPos = posScreen - arrowLength * wing1Dir; break; }
            case 2: { finalPos = posScreen - arrowLength * wing2Dir; break; }
            case 3: { finalPos = posScreen - arrowLength * wing1Dir; break; }
            case 4: { finalPos = posScreen; break; }
            case 5: { finalPos = posScreen - arrowLength * wing2Dir; break; }
            default: { finalPos = posScreen; }
        }
    }
    
    vec2 clipPos = (finalPos / uResolution) * 2.0 - 1.0;
    gl_Position = vec4(clipPos.x, -clipPos.y, 0.0, 1.0);
    vColor = aColor;
    vDistToEdge = dist;
}
