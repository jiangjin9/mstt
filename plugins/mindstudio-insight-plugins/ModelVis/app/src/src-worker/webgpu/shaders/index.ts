/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import edgeShader from './edge.wgsl';
import edgeCullShader from './edge_cull.wgsl';
import edgeFinalizeShader from './edge_finalize.wgsl';
import nodeShader from './node.wgsl';
import nodeCullShader from './node_cull.wgsl';
import nodeFinalizeShader from './node_finalize.wgsl';
import textShader from './text.wgsl';
import textCullShader from './text_cull.wgsl';
import textFinalizeShader from './text_finalize.wgsl';
import textWidthShader from './text_width.wgsl';
import polygonShader from './polygon.wgsl';
import polygonCullShader from './polygon_cull.wgsl';
import polygonFinalizeShader from './polygon_finalize.wgsl';

const shaders = {
    node: nodeShader,
    edge: edgeShader,
    text: textShader,
    nodeCull: nodeCullShader,
    nodeFinalize: nodeFinalizeShader,
    edgeCull: edgeCullShader,
    edgeFinalize: edgeFinalizeShader,
    textWidth: textWidthShader,
    textCull: textCullShader,
    textFinalize: textFinalizeShader,
    polygon: polygonShader,
    polygonCull: polygonCullShader,
    polygonFinalize: polygonFinalizeShader,
};

export default shaders;
