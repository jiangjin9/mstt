/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import shaders from '../shaders'
import { Program } from './Program'
import { ALPHA_BLEND, DEPTH_STENCIL_OVERLAY } from './config'

export class PolygonProgram extends Program {
    private sampleCount: number

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, sampleCount = 4) {
        super(device, format, uniformBindGroupLayout)
        this.sampleCount = sampleCount
    }

    async initialize(): Promise<void> {
        const shaderModule = this.createShaderModule('Polygon Shader', shaders.polygon)
        const pipelineLayout = this.device.createPipelineLayout({
            label: 'Polygon Pipeline Layout',
            bindGroupLayouts: [this.uniformBindGroupLayout]
        })
        this.renderPipeline = this.device.createRenderPipeline({
            label: 'Polygon Render Pipeline',
            layout: pipelineLayout,
            vertex: {
                module: shaderModule,
                entryPoint: 'vs_main',
                buffers: [
                    {
                        arrayStride: 10 * 4,
                        stepMode: 'instance',
                        attributes: [
                            { shaderLocation: 0, offset: 0, format: 'float32x2' },
                            { shaderLocation: 1, offset: 8, format: 'float32x2' },
                            { shaderLocation: 2, offset: 16, format: 'float32x4' },
                            { shaderLocation: 3, offset: 32, format: 'float32' },
                            { shaderLocation: 4, offset: 36, format: 'float32' },
                        ],
                    }
                ]
            },
            fragment: {
                module: shaderModule,
                entryPoint: 'fs_main',
                targets: [{ format: this.format, blend: ALPHA_BLEND }]
            },
            primitive: {
                topology: 'triangle-strip',
                stripIndexFormat: 'uint32'
            },
            multisample: { count: this.sampleCount },
            depthStencil: DEPTH_STENCIL_OVERLAY
        })
    }
}
