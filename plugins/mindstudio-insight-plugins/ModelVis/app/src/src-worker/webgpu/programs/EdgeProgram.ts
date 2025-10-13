/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Program } from "./Program";

export class EdgeProgram extends Program {
    private sampleCount: number;

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, sampleCount: number = 4) {
        super(device, format, uniformBindGroupLayout);
        this.sampleCount = sampleCount;
    }

    async initialize(): Promise<void> {
        const shaderModule = this.createShaderModule("Edge Shader", this.getShaderCode());
        const pipelineLayout = this.device.createPipelineLayout({
            label: "Edge Pipeline Layout",
            bindGroupLayouts: [this.uniformBindGroupLayout],
        });
        this.renderPipeline = this.device.createRenderPipeline({
            label: "Edge Render Pipeline",
            layout: pipelineLayout,
            vertex: {
                module: shaderModule,
                entryPoint: "vs_main",
                buffers: [
                    {
                        arrayStride: 14 * 4,
                        stepMode: "instance",
                        attributes: [
                            { shaderLocation: 0, offset: 0, format: "float32x2" },
                            { shaderLocation: 1, offset: 8, format: "float32x2" },
                            { shaderLocation: 2, offset: 16, format: "float32x4" },
                            { shaderLocation: 3, offset: 32, format: "float32" },
                            { shaderLocation: 4, offset: 36, format: "float32" },
                            { shaderLocation: 5, offset: 40, format: "float32x2" },
                            { shaderLocation: 6, offset: 48, format: "float32x2" },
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
                topology: "triangle-strip",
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
            }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;

            fn cubicBezier(t: f32, p0: vec2f, c1: vec2f, c2: vec2f, p1: vec2f) -> vec2f {
                let u = 1.0 - t;
                let tt = t * t;
                let uu = u * u;
                let uuu = uu * u;
                let ttt = tt * t;
                return uuu * p0 + 3.0 * uu * t * c1 + 3.0 * u * tt * c2 + ttt * p1;
            }

            fn derivative(t: f32, p0: vec2f, c1: vec2f, c2: vec2f, p1: vec2f) -> vec2f {
                let u = 1.0 - t;
                let uu = u * u;
                let t2 = t * t;
                return 3.0 * (uu * (c1 - p0) + 2.0 * u * t * (c2 - c1) + t2 * (p1 - c2));
            }

            @vertex
            fn vs_main(
                @builtin(vertex_index) vertex_index: u32,
                @location(0) p0: vec2<f32>,
                @location(1) p1: vec2<f32>,
                @location(2) inColor: vec4<f32>,
                @location(3) width: f32, // 屏幕像素宽度（已经是像素，无需再乘缩放）
                @location(4) kind: f32,
                @location(5) c1: vec2<f32>,
                @location(6) c2: vec2<f32>,
            ) -> VSOut {
                // 将端点变换到屏幕空间（像素）
                let p0s = (uniforms.transform * vec3<f32>(p0, 1.0)).xy;
                let p1s = (uniforms.transform * vec3<f32>(p1, 1.0)).xy;
                let c1s = (uniforms.transform * vec3<f32>(c1, 1.0)).xy;
                let c2s = (uniforms.transform * vec3<f32>(c2, 1.0)).xy;

                var finalPos = vec2f(0.0, 0.0);

                if (kind < 0.5) {
                    let numSegments = 64.0;
                    let vertexInPair = vertex_index % 2;
                    let segmentIdx = vertex_index / 2;
                    let t = f32(segmentIdx) / (numSegments - 1.0);

                    let pos = cubicBezier(t, p0s, c1s, c2s, p1s);
                    let tangent = derivative(t, p0s, c1s, c2s, p1s);
                    let tangentLength = length(tangent);
                    let safeTangent = select(tangent, vec2f(1.0, 0.0), tangentLength < 1e-5);
                    let normal = normalize(vec2f(-safeTangent.y, safeTangent.x));
                    let offset = normal * width * 0.5;
                    finalPos = pos;

                    let isLastTriangleStrip = vertex_index >= 122u;
                    let shouldDrawArrow = kind == 1;
                    if (vertexInPair == 0) {
                        finalPos += offset;
                    } else {
                        finalPos -= offset;
                    }
                } else {
                    let finalDir = normalize(p1s - c2s);
                    let finalNormal = vec2f(-finalDir.y, finalDir.x);
                    let arrowAngle = 30.0 * 3.1415926535 / 180.0;
                    let arrowLength = width * 8.0;

                    let wing1Dir = normalize(cos(arrowAngle) * finalDir + sin(arrowAngle) * finalNormal);
                    let wing2Dir = normalize(cos(arrowAngle) * finalDir - sin(arrowAngle) * finalNormal);

                    // 使用 0~5 的 vertex_index 绘制两个三角形：(0,1,2) 和 (2,1,3)
                    switch (vertex_index) {
                        case 0u: { finalPos = p1s; break; }
                        case 1u: { finalPos = p1s - arrowLength * wing1Dir; break; }
                        case 2u: { finalPos = p1s - arrowLength * wing2Dir; break; }
                        case 3u: { finalPos = p1s - arrowLength * wing1Dir; break; }
                        case 4u: { finalPos = p1s; break; }
                        case 5u: { finalPos = p1s - arrowLength * wing2Dir; break; }
                        default: { finalPos = p1s; }
                    }
                }

                let clip_pos = (finalPos / uniforms.resolution) * 2.0 - 1.0;
                var out: VSOut;
                out.position = vec4<f32>(clip_pos.x, -clip_pos.y, 0.0, 1.0);
                out.color = inColor;
                return out;
            }

            @fragment
            fn fs_main(in: VSOut) -> @location(0) vec4<f32> {
                return in.color;
            }
        `;
    }

    destroy() {
        super.destroy();
    }
}
