#version 300 es
/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

precision highp float;

in vec4 vColor;
in float vDistToEdge;

out vec4 fragColor;

void main() {
    fragColor = vColor;
}
