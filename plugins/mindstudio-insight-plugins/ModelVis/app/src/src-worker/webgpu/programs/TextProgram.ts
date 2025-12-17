/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import type GlyphAtlas from '../GlyphAtlas';
import shaders from '../shaders';
import { Program } from './Program';
import { ALPHA_BLEND, DEPTH_STENCIL_OVERLAY } from './config';

export class TextProgram extends Program {
    private textBindGroup!: GPUBindGroup;
    private textBindGroupLayout!: GPUBindGroupLayout;
    private sampleCount: number;
    atlas: GlyphAtlas;

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, atlas: GlyphAtlas, sampleCount = 4) {
        super(device, format, uniformBindGroupLayout);
        this.atlas = atlas;
        this.sampleCount = sampleCount;
    }

    initialize(): void {
        this.textBindGroupLayout = this.device.createBindGroupLayout({
            label: 'SDF Text BindGroupLayout',
            entries: [
                {
                    binding: 0,
                    visibility: GPUShaderStage.FRAGMENT,
                    sampler: {}
                },
                {
                    binding: 1,
                    visibility: GPUShaderStage.FRAGMENT,
                    texture: { sampleType: 'float' }
                }
            ]
        });

        const shader = this.createShaderModule('Text SDF Shader', shaders.text);
        this.renderPipeline = this.device.createRenderPipeline({
            label: 'Text SDF Pipeline',
            layout: this.device.createPipelineLayout({
                bindGroupLayouts: [this.uniformBindGroupLayout, this.textBindGroupLayout]
            }),
            vertex: {
                module: shader,
                entryPoint: 'vs_main',
                buffers: [
                    {
                        arrayStride: 12 * 4,
                        stepMode: 'instance',
                        attributes: [
                            {
                                shaderLocation: 0,
                                offset: 0,
                                format: 'float32x2'
                            },
                            {
                                shaderLocation: 1,
                                offset: 8,
                                format: 'float32x2'
                            },
                            {
                                shaderLocation: 2,
                                offset: 16,
                                format: 'float32x4'
                            },
                            {
                                shaderLocation: 3,
                                offset: 32,
                                format: 'float32x4'
                            }
                        ]
                    }
                ]
            },
            fragment: {
                module: shader,
                entryPoint: 'fs_main',
                targets: [{ format: this.format, blend: ALPHA_BLEND }]
            },
            primitive: { topology: 'triangle-list' },
            multisample: { count: this.sampleCount },
            depthStencil: DEPTH_STENCIL_OVERLAY
        });
        this.textBindGroup = this.device.createBindGroup({
            layout: this.textBindGroupLayout,
            entries: [
                { binding: 0, resource: this.atlas.sampler },
                { binding: 1, resource: this.atlas.texture.createView() }
            ]
        });
    }

    drawIndirect(params: { renderPass: GPURenderPassEncoder, instanceBuffer: GPUBuffer, argsBuffer: GPUBuffer, uniformBindGroup: GPUBindGroup }): void {
        super.drawIndirect({ ...params, additionalBindGroups: [this.textBindGroup] });
    }
}
