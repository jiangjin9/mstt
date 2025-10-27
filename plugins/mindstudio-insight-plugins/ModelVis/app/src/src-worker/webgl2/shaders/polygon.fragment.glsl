#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

in vec4 vColor;
in float vLineType;
in float vDist;
in float vLength;


uniform vec2 uScale;

out vec4 fragColor;

void main() {
    if (vLineType < 0.5) {
        fragColor = vColor;
        return;
    }

    float pxScale = max(uScale.x,uScale.y);
    float dashPx = 20.0 * pxScale;
    float gapPx = 10.0 * pxScale;
    float patternPx = dashPx + gapPx;

    // 当前片段在线段上的屏幕距离
    float distInPixels = vDist * vLength;

    // 计算虚线相位
    float phase = distInPixels - patternPx * floor(distInPixels / patternPx);

    // 裁剪：只保留 dash 部分
    if (phase >= dashPx) { discard; }
    fragColor = vColor;
}
