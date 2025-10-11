/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Program } from "./Program";

export class PolygonProgram extends Program {
    private sampleCount: number;

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, sampleCount: number = 4) {
        super(device, format, uniformBindGroupLayout);
        this.sampleCount = sampleCount;
    }

    async initialize(): Promise<void> {
        const shaderModule = this.createShaderModule("Edge Shader", this.getShaderCode());
        const pipelineLayout = this.device.createPipelineLayout({
            label: "Polygon Pipeline Layout",
            bindGroupLayouts: [this.uniformBindGroupLayout],
        });
        this.renderPipeline = this.device.createRenderPipeline({
            label: "Polygon Render Pipeline",
            layout: pipelineLayout,
            vertex: {
                module: shaderModule,
                entryPoint: "vs_main",
                buffers: [
                    {
                        arrayStride: 10 * 4,
                        stepMode: "instance",
                        attributes: [
                            { shaderLocation: 0, offset: 0, format: "float32x2" },
                            { shaderLocation: 1, offset: 8, format: "float32x2" },
                            { shaderLocation: 2, offset: 16, format: "float32x4" },
                            { shaderLocation: 3, offset: 32, format: "float32" },
                            { shaderLocation: 4, offset: 36, format: "float32" },
                        ],
                    },
                ],
            },
            fragment: {
                module: shaderModule,
                entryPoint: "fs_main",
                targets: [{ format: this.format }],
            },
            primitive: {
                topology: "triangle-list",
            },
            multisample: { count: this.sampleCount },
            depthStencil: {
                format: "depth24plus",
                depthWriteEnabled: false,
                depthCompare: "always",
            },
        });
    }

    drawIndirect(params: {
        renderPass: GPURenderPassEncoder;
        instanceBuffer: GPUBuffer;
        argsBuffer: GPUBuffer;
        uniformBindGroup: GPUBindGroup;
    }) {
        const { renderPass, instanceBuffer, argsBuffer, uniformBindGroup } = params;
        renderPass.setPipeline(this.renderPipeline);
        renderPass.setVertexBuffer(0, instanceBuffer);
        renderPass.setBindGroup(0, uniformBindGroup);
        renderPass.drawIndirect(argsBuffer, 0);
    }

    private getShaderCode(): string {
        return `
            struct Uniforms {
                transform: mat3x3<f32>,
                resolution: vec2<f32>,
            }

            struct VSOut {
                @builtin(position) position: vec4<f32>,
                @location(0) color: vec4<f32>,
                @location(1) lineType: f32,
                @location(2) dist: f32,
                @location(3) length: f32,
            }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;

            @vertex
            fn vs_main(
                @builtin(vertex_index) vertex_index: u32,
                @location(0) p0: vec2<f32>,
                @location(1) p1: vec2<f32>,
                @location(2) color: vec4<f32>,
                @location(3) width: f32, // 屏幕像素宽度（已经是像素，无需再乘缩放）
                @location(4) lineType: f32,
            ) -> VSOut {
                // 将端点变换到屏幕空间（像素）
                let p0s = (uniforms.transform * vec3<f32>(p0, 1.0)).xy;
                let p1s = (uniforms.transform * vec3<f32>(p1, 1.0)).xy;
                let dir = p1s - p0s;
                let len = max(length(dir), 1e-6);
                let n = dir / len;
                // width 已经是像素宽度
                let widthPx = max(width, 0.5);
                let perpS = vec2<f32>(-n.y, n.x) * (widthPx * 0.5);

                // 端点向前后各延长，减小分段之间的缝隙
                let extend = widthPx / 2.0; // 约等于线宽
                let p0e = p0s - n * extend;
                let p1e = p1s + n * extend;

                var posS: vec2<f32>;

                // IMPORTANT: vertex_index 不会在实例间重置，因此要取模到 [0..5]
                let idx: u32 = vertex_index % 6u;
                var dist: f32 = 0.0;  // 沿线段的距离权重
                // line quad in screen space: 6 vertices
                switch (idx) {
                    case 0u: { posS = p0e + perpS; dist = 0.0; }
                    case 1u: { posS = p0e - perpS; dist = 0.0; }
                    case 2u: { posS = p1e + perpS; dist = 1.0; }
                    case 3u: { posS = p0e - perpS; dist = 0.0; }
                    case 4u: { posS = p1e - perpS; dist = 1.0; }
                    default: { posS = p1e + perpS; dist = 1.0; }
                }

                let clip_pos = (posS / uniforms.resolution) * 2.0 - 1.0;

                var out: VSOut;
                out.position = vec4<f32>(clip_pos.x, -clip_pos.y, 0.0, 1.0);
                out.color = color;
                out.lineType = lineType;
                out.dist = dist;
                out.length = len;
                return out;
            }

            @fragment
            fn fs_main(in: VSOut) -> @location(0) vec4<f32> {
                if (in.lineType < 0.5) {
                    return in.color;
                }

                // 从 transform 提取 X 和 Y 的缩放
                let pxScale = max(
                    length(vec2<f32>(uniforms.transform[0].x, uniforms.transform[0].y)),
                    length(vec2<f32>(uniforms.transform[1].x, uniforms.transform[1].y))
                );

                // 定义虚线长度和间隔,转换为屏幕像素
                let dashPx = 20.0 * pxScale;
                let gapPx = 10.0 * pxScale;
                let patternPx = dashPx + gapPx;

                // 当前片段在线段上的屏幕距离
                let distInPixels = in.dist * in.length;

                // 计算虚线相位
                let phase = distInPixels - patternPx * floor(distInPixels / patternPx);

                // 裁剪：只保留 dash 部分
                if (phase >= dashPx) {
                    discard;
                }

                return in.color;
            }
        `;
    }

    destroy() {
        super.destroy();
    }
}
