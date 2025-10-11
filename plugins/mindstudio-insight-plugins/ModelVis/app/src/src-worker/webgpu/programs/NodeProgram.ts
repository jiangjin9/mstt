/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Program } from "./Program";
export class NodeProgram extends Program {
    private sampleCount: number;

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, sampleCount: number = 4) {
        super(device, format, uniformBindGroupLayout);
        this.sampleCount = sampleCount;
    }

    async initialize(): Promise<void> {
        const shaderModule = this.createShaderModule("Node Shader", this.getShaderCode());
        const pipelineLayout = this.device.createPipelineLayout({
            label: "Node Pipeline Layout",
            bindGroupLayouts: [this.uniformBindGroupLayout],
        });
        this.renderPipeline = this.device.createRenderPipeline({
            label: "Node Render Pipeline",
            layout: pipelineLayout,
            vertex: {
                module: shaderModule,
                entryPoint: "vs_main",
                buffers: [
                    {
                        arrayStride: 12 * 4,
                        stepMode: "instance",
                        attributes: [
                            { shaderLocation: 0, offset: 0, format: "float32x2" },
                            { shaderLocation: 1, offset: 8, format: "float32x2" },
                            { shaderLocation: 2, offset: 16, format: "float32x4" },
                            { shaderLocation: 3, offset: 32, format: "float32" },
                            { shaderLocation: 4, offset: 36, format: "float32" },
                            { shaderLocation: 5, offset: 40, format: "float32" },
                            { shaderLocation: 6, offset: 44, format: "float32" },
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

            struct VertexOutput {
                @builtin(position) position: vec4<f32>,
                @location(0) color: vec4<f32>,
                @location(1) local: vec2<f32>,
                @location(2) size: vec2<f32>,
                @location(3) strokeWidthPx: f32,
                @location(4) isDynamic: f32,
                @location(5) mode: f32,
            }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;

            var<private> quad_vertices: array<vec2<f32>, 6> = array<vec2<f32>, 6>(
                vec2<f32>(0.0, 0.0),  
                vec2<f32>(1.0, 0.0), 
                vec2<f32>(1.0, 1.0), 
                vec2<f32>(0.0, 0.0),  
                vec2<f32>(1.0, 1.0), 
                vec2<f32>(0.0, 1.0)   
            );

            @vertex
            fn vs_main(
                @builtin(vertex_index) vertex_index: u32,
                @builtin(instance_index) instance_index: u32,
                @location(0) instance_pos: vec2<f32>,
                @location(1) instance_size: vec2<f32>,
                @location(2) instance_color: vec4<f32>,
                @location(3) strokeWidthPx: f32,
                @location(4) isDynamic: f32,
                @location(5) mode: f32,
                @location(6) zKey: f32,
            ) -> VertexOutput {
                let vertex = quad_vertices[vertex_index];
                let world_pos = instance_pos + vertex * instance_size;
                let transformed = uniforms.transform * vec3<f32>(world_pos, 1.0);
                let clip_pos = (transformed.xy / uniforms.resolution) * 2.0 - 1.0;

                var output: VertexOutput;
                // stable depth ordering across frames using per-instance zKey
                output.position = vec4<f32>(clip_pos.x, -clip_pos.y, zKey, 1.0);
                output.color = instance_color;
                output.local = vertex;
                output.size = instance_size;
                output.strokeWidthPx = strokeWidthPx;
                output.isDynamic = isDynamic;
                output.mode = mode;
                return output;
            }

            @fragment
            fn fs_main(input: VertexOutput) -> @location(0) vec4<f32> {
                if (input.mode < 0.5) {
                    // Fill
                    if(input.isDynamic > 0.5) {
                        let pxScale = max(
                            length(vec2<f32>(uniforms.transform[0].x, uniforms.transform[0].y)),
                            length(vec2<f32>(uniforms.transform[1].x, uniforms.transform[1].y))
                        );
                        let localPx = input.local * input.size * pxScale;
                        let nodePxSize = input.size * pxScale;
                        let arrowHeight = 15.0 * pxScale; // 箭头的高度
                        let arrowWidth = 15.0 * pxScale;  // 箭头的宽度

                        // 计算箭头的三个顶点坐标
                        let xStart = nodePxSize.x - arrowWidth;
                        let yStart = nodePxSize.y;
                        let xEnd = xStart + arrowWidth;
                        let yEnd = yStart - arrowHeight;

                        // 判断当前像素是否在箭头区域内
                        if ((localPx.x >= xStart && localPx.x <= xEnd) &&
                            (localPx.y <= yStart && localPx.y >= yEnd) &&
                            (localPx.y > -(localPx.x - xStart) / (xEnd - xStart) * (yStart - yEnd) + yStart)) {
                            return input.color;
                        }
                            discard;
                    }
                    
                    return input.color;
                }
                // Stroke (ring + dash)
                // Approximate pixel scale from transform (uniform scale expected)
                let a = uniforms.transform[0].x; let b = uniforms.transform[0].y;
                let c = uniforms.transform[1].x; let d = uniforms.transform[1].y;
                let scaleX = max(1e-6, length(vec2<f32>(a, b)));
                let scaleY = max(1e-6, length(vec2<f32>(c, d)));
                let widthPx = input.size.x * scaleX;
                let heightPx = input.size.y * scaleY;

                let u = input.local.x;
                let v = input.local.y;
                let du = min(u, 1.0 - u);
                let dv = min(v, 1.0 - v);
                let distOuterPx = min(du * widthPx, dv * heightPx);
                if (distOuterPx > input.strokeWidthPx) { discard; }

                var s: f32;
                if (dv <= du) {
                    if (v <= 0.5) {
                        s = u * widthPx;
                    } else {
                        s = (1.0 - u) * widthPx + widthPx + heightPx;
                    }
                    } else {
                    if (u <= 0.5) {
                        s = (1.0 - v) * heightPx + widthPx;
                    } else {
                        s = v * heightPx + 2.0 * widthPx + heightPx;
                    }
                }
                return input.color;
            }
        `;
    }

    destroy() {
        super.destroy();
    }
}
