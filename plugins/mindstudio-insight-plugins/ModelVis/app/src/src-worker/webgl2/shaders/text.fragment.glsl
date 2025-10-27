#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

in vec2 vUV;
in vec4 vColor;

uniform sampler2D uAtlasSampler;
uniform vec2 uScale;

out vec4 fragColor;

void main() {
    vec4 s = texture(uAtlasSampler, vUV);
    float sVal = s.r;
    float sd = sVal - 0.5;
    float adaptiveW = fwidth(sVal);
    adaptiveW = clamp(adaptiveW * 0.7, 0.001, 0.08);
    float pxScale = max(uScale.x,uScale.y);

    float w = adaptiveW;
    if (pxScale > 2.4) {
        w = adaptiveW;
    } else if (pxScale > 1.8) {
        w = pxScale * 0.2;
    } else if (pxScale > 1.4){
        w = pxScale * 0.4;
    } else if (pxScale > 1.0) {
        w = pxScale * 0.6;
    } else if (pxScale > 0.88) {
        w = pxScale * 0.6;
    } else if (pxScale > 0.8) {
        w = pxScale * 0.9;
    } else if (pxScale > 0.7) {
        w = pxScale * 1.0;
    } else {
        w = pxScale * 1.3;
    }

    float alpha = smoothstep(-w, w, sd);
    fragColor = vec4(vColor.rgb, vColor.a * alpha);
}
