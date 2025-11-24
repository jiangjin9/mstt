/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Program } from "./Program";
import { GlyphAtlas } from "../text/GlyphAtlas";

export class TextProgram extends Program {
    #atlas: GlyphAtlas;
    private textBindGroup!: GPUBindGroup;
    private textBindGroupLayout!: GPUBindGroupLayout;
    private sampleCount: number;

    constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout, atlas: GlyphAtlas, sampleCount: number = 4) {
        super(device, format, uniformBindGroupLayout);
        this.#atlas = atlas;
        this.sampleCount = sampleCount;
    }

    getAtlas(): GlyphAtlas { return this.#atlas; }

    async initialize(): Promise<void> {
        this.textBindGroupLayout = this.device.createBindGroupLayout({
            label: "SDF Text BindGroupLayout",
            entries: [
                {
                    binding: 0,
                    visibility: GPUShaderStage.FRAGMENT,
                    sampler: {},
                },
                {
                    binding: 1,
                    visibility: GPUShaderStage.FRAGMENT,
                    texture: { sampleType: "float" },
                },
            ],
        });
        const shaderCode = this.getShaderCode();
        const shader = this.createShaderModule("Text SDF Shader", shaderCode);
        this.renderPipeline = this.device.createRenderPipeline({
            label: "Text SDF Pipeline",
            layout: this.device.createPipelineLayout({
                bindGroupLayouts: [
                    this.uniformBindGroupLayout,
                    this.textBindGroupLayout,
                ],
            }),
            vertex: {
                module: shader,
                entryPoint: "vs_main",
                buffers: [
                    {
                        arrayStride: 12 * 4,
                        stepMode: "instance",
                        attributes: [
                            {
                                shaderLocation: 0,
                                offset: 0,
                                format: "float32x2",
                            },
                            {
                                shaderLocation: 1,
                                offset: 8,
                                format: "float32x2",
                            },
                            {
                                shaderLocation: 2,
                                offset: 16,
                                format: "float32x4",
                            },
                            {
                                shaderLocation: 3,
                                offset: 32,
                                format: "float32x4",
                            },
                        ],
                    },
                ],
            },
            fragment: {
                module: shader,
                entryPoint: "fs_main",
                targets: [
                    {
                        format: this.format,
                        blend: {
                            color: {
                                srcFactor: "src-alpha",
                                dstFactor: "one-minus-src-alpha",
                                operation: "add",
                            },
                            alpha: {
                                srcFactor: "one",
                                dstFactor: "one-minus-src-alpha",
                                operation: "add",
                            },
                        },
                    },
                ],
            },
            primitive: { topology: "triangle-list" },
            multisample: { count: this.sampleCount },
            depthStencil: {
                format: "depth24plus",
                depthWriteEnabled: false,
                depthCompare: "always",
            },
        });
        this.textBindGroup = this.device.createBindGroup({
            layout: this.textBindGroupLayout,
            entries: [
                { binding: 0, resource: this.#atlas.sampler },
                { binding: 1, resource: this.#atlas.texture.createView() },
            ],
        });
    }

    drawIndirect(params: {
        renderPass: GPURenderPassEncoder;
        instanceBuffer: GPUBuffer;
        argsBuffer: GPUBuffer;
        uniformBindGroup: GPUBindGroup;
    }): void {
        const { renderPass, instanceBuffer, argsBuffer, uniformBindGroup } = params;
        renderPass.setPipeline(this.renderPipeline);
        renderPass.setVertexBuffer(0, instanceBuffer);
        renderPass.setBindGroup(0, uniformBindGroup);
        renderPass.setBindGroup(1, this.textBindGroup);
        renderPass.drawIndirect(argsBuffer, 0);
    }

    private getShaderCode(): string {
        const sampleChannel: "r" | "a" = this.#atlas.getPreferredChannel();
        const invert = this.#atlas.getPreferredInvert();
        const texSample = "textureSample(atlasTexture, atlasSampler, in.uv)";
        const sampleExpr = sampleChannel === "a" ? `${texSample}.a` : `${texSample}.r`;
        const sdExpr = invert ? "(0.5 - s)" : "(s - 0.5)";
        return `
            struct Uniforms {
                transform: mat3x3f,
                viewport: vec2f,
                time: f32,
                _padding: f32,
            }

            struct VSOut {
            @builtin(position) position: vec4f,
            @location(0) uv: vec2f,
            @location(1) color: vec4f,
            }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;
            @group(1) @binding(0) var atlasSampler: sampler;
            @group(1) @binding(1) var atlasTexture: texture_2d<f32>;

            @vertex
            fn vs_main(
            @builtin(vertex_index) vid: u32,
            @location(0) pos: vec2f,
            @location(1) size: vec2f,
            @location(2) uvRect: vec4f,
            @location(3) color: vec4f,
            ) -> VSOut {
                var out: VSOut;

                let corner = array<vec2f, 6>(
                    vec2f(0.0, 0.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0),
                    vec2f(0.0, 0.0), vec2f(1.0, 1.0), vec2f(0.0, 1.0)
                );
                var uvCorner = array<vec2f, 6>(
                    vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.y), vec2f(uvRect.z, uvRect.w),
                    vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.w), vec2f(uvRect.x, uvRect.w)
                );


                let idx: u32 = vid % 6u;
                let local = corner[idx] * size + pos;
                let transformed = uniforms.transform * vec3f(local, 1.0);
                let clip_pos = (transformed.xy / uniforms.viewport) * 2.0 - 1.0;

                out.position = vec4f(clip_pos.x, -clip_pos.y, 0.0, 1.0);
                out.uv = uvCorner[idx];
                out.color = color;
                return out;
            }

            @fragment
            fn fs_main(in: VSOut) -> @location(0) vec4f {
                let s = ${sampleExpr};

                var sd = ${sdExpr};
                var w = clamp(max(fwidth(s), 0.01), 0.001, 0.1);
                var alpha = smoothstep(-w, w, sd);
                return vec4f(in.color.rgb, in.color.a * alpha);
            }
        `;
    }
}
