/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import edgeFragmentShader from './edge.fragment.glsl';
import edgeVertexShader from './edge.vertex.glsl';
import nodeFragmentShader from './node.fragment.glsl';
import nodeVertexShader from './node.vertex.glsl';
import textFragmentShader from './text.fragment.glsl';
import textVertexShader from './text.vertex.glsl';
import polygonVertexShader from './polygon.vertex.glsl';
import polygonFragmentShader from './polygon.fragment.glsl';

const shaders = {
    node: {
        vertexShader: nodeVertexShader,
        fragmentShader: nodeFragmentShader
    },
    edge: {
        vertexShader: edgeVertexShader,
        fragmentShader: edgeFragmentShader
    },
    text: {
        vertexShader: textVertexShader,
        fragmentShader: textFragmentShader
    },
    polygon: {
        vertexShader: polygonVertexShader,
        fragmentShader: polygonFragmentShader
    },
} as const;

export default shaders;
