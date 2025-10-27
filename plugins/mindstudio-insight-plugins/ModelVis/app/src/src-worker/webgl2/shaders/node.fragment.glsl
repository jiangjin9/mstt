#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

in vec4 vColor;
in vec2 vLocal;
in vec2 vSize;
in float vStrokeWidthPx;
in float vDashLenPx;
in float vGapLenPx;
in float vMode;
in float vIsDynamic;

uniform vec2 uScale;

out vec4 fragColor;

float sdBox(vec2 p, vec2 halfSize) {
    vec2 q = abs(p) - halfSize;
    return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0);
}

void main() {
    float scaleX = max(1e-6, uScale.x);
    float scaleY = max(1e-6, uScale.y);
    float widthPx = vSize.x * scaleX;
    float heightPx = vSize.y * scaleY;

    vec2 center = vec2(widthPx, heightPx) * 0.5;
    vec2 localPx = vec2(vLocal.x * widthPx, vLocal.y * heightPx);
    vec2 p = localPx - center;
    vec2 halfSize = center;

    float dist = sdBox(p, halfSize);

    // 填充模式：仅在内部显示
    if (vMode < 0.5) {
        if (vIsDynamic > 0.5) {
            vec2 localPx = vLocal * vSize * uScale;
            vec2 nodePxSize = vSize * uScale;
            float arrowHeight = 15.0 * uScale.y; // 箭头的高度
            float arrowWidth = 15.0 * uScale.x;  // 箭头的宽度

            // 计算箭头的三个顶点坐标
            float xStart = nodePxSize.x - arrowWidth;
            float yStart = nodePxSize.y;
            float xEnd = xStart + arrowWidth;
            float yEnd = yStart - arrowHeight;

            // 判断当前像素是否在箭头区域内
            if ((localPx.x >= xStart && localPx.x <= xEnd) &&
                (localPx.y <= yStart && localPx.y >= yEnd) &&
                (localPx.y > -(localPx.x - xStart) / (xEnd - xStart) * (yStart - yEnd) + yStart)) {
                fragColor = vColor;
                return;
            }
            discard;
        }
        if (dist > 0.0) { discard; }
        fragColor = vColor;
        return;
    }

    float alpha = smoothstep(-vStrokeWidthPx-1.0, -vStrokeWidthPx, dist);

    if (alpha <= 0.01) { discard; }

    fragColor = vColor * alpha;
}