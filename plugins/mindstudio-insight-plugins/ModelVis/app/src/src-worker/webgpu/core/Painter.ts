/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { ProgramManager } from "./ProgramManager";
import { Layer } from "../layers/Layer";
import { NodeLayer } from "../layers/NodeLayer";
import { EdgeLayer } from "../layers/EdgeLayer";
import { TextLayer } from "../layers/TextLayer";
import { PolygonLayer } from "../layers/PolygonLayer";
import { packUniforms2D } from "./uniforms";
export class Painter {
    private device!: GPUDevice;
    private context!: GPUCanvasContext;
    private canvas: OffscreenCanvas;
    private programManager!: ProgramManager;
    private layers: Map<string, Layer> = new Map();
    private uniformBuffer!: GPUBuffer;
    private format!: GPUTextureFormat;
    private msaaTexture: GPUTexture | null = null;
    private msaaSampleCount = 4;
    private msaaWidth = 0;
    private msaaHeight = 0;
    private depthTexture: GPUTexture | null = null;
    private depthWidth = 0;
    private depthHeight = 0;

    constructor(canvas: OffscreenCanvas) {
        this.canvas = canvas;
    }

    private ensureDepthTexture(width: number, height: number): void {
        const w = Math.max(1, Math.floor(width));
        const h = Math.max(1, Math.floor(height));
        const needNew = !this.depthTexture || this.depthWidth !== w || this.depthHeight !== h;
        if (needNew) {
            this.depthTexture?.destroy?.();
            this.depthTexture = this.device.createTexture({
                label: "Depth Buffer",
                size: { width: w, height: h },
                sampleCount: this.msaaSampleCount,
                format: "depth24plus",
                usage: GPUTextureUsage.RENDER_ATTACHMENT,
            });
            this.depthWidth = w;
            this.depthHeight = h;
        }
    }

    async initialize(): Promise<boolean> {
        const adapter = await navigator.gpu.requestAdapter();
        if (adapter === null) {
            return false;
        }
        this.device = await adapter.requestDevice({
            requiredLimits: {
                maxStorageBufferBindingSize: adapter.limits.maxStorageBufferBindingSize
            }
        });
        this.context = this.canvas.getContext("webgpu")!;
        this.format = (navigator as any).gpu.getPreferredCanvasFormat();
        this.context.configure({
            device: this.device,
            format: this.format,
            alphaMode: "premultiplied",
        });
        this.programManager = new ProgramManager(this.device, this.format, this.msaaSampleCount);
        await this.programManager.initialize();
        this.uniformBuffer = this.device.createBuffer({
            size: 64,
            usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
        });
        await this.initializeLayers();
        return true;
    }

    private async initializeLayers(): Promise<void> {
        this.layers.set("edge", new EdgeLayer(this.device, this.programManager.edgeProgram, this.uniformBuffer,
            { type: "edges" }));
        this.layers.set("highlightEdge", new EdgeLayer(this.device, this.programManager.highlightEdgeProgram, this.uniformBuffer,
            { type: "highlightEdge", color: "#E0366A" }));
        this.layers.set("node", new NodeLayer(this.device, this.programManager.nodeProgram, this.uniformBuffer,
            { type: "nodes" }));
        this.layers.set("highlightNode", new NodeLayer(this.device, this.programManager.highlightNodeProgram, this.uniformBuffer,
            { type: "highlightNode" }));
        this.layers.set("text", new TextLayer(this.device, this.programManager.textProgram, this.uniformBuffer));
        this.layers.set("cluster", new PolygonLayer(this.device, this.programManager.clusterProgram, this.uniformBuffer,
            { type: "clusters", lightColor: "#333333", darkColor: "#f8f8f8" }));
        this.layers.set("fsg", new PolygonLayer(this.device, this.programManager.fsgProgram, this.uniformBuffer,
            { type: "fsg", color: '#6440B4', width: 3, isDashed: true }));
    }

    render(data: RenderData, options: RenderOptions, updateList: Array<LayerType>): void {
        if (this.context === null) {
            return;
        }
        this.updateTransform(options);
        let clearColor = { r: 0, g: 0, b: 0, a: 0 } as GPUColor;
        const commandEncoder = this.device.createCommandEncoder();
        const textureView = this.context.getCurrentTexture().createView();
        const renderOptions = {
            ...options,
            uniformBuffer: this.uniformBuffer,
        };

        for (const [key, layer] of this.layers) {
            if (updateList.includes(key as LayerType) && "prepareGPUCull" in layer) {
                layer.prepareGPUCull(data, renderOptions);
            }
        }
        for (const [_key, layer] of this.layers) {
            if ("executeGPUCull" in layer) {
                layer.executeGPUCull(commandEncoder);
            }
        }

        let renderPass: GPURenderPassEncoder;
        if (this.msaaSampleCount > 1) {
            const msaaWidth = this.canvas.width;
            const msaaHeight = this.canvas.height;
            this.ensureMsaaTexture(msaaWidth, msaaHeight);
            this.ensureDepthTexture(msaaWidth, msaaHeight);
            renderPass = commandEncoder.beginRenderPass({
                colorAttachments: [
                    {
                        view: (this.msaaTexture as GPUTexture).createView(),
                        resolveTarget: textureView,
                        clearValue: clearColor,
                        loadOp: "clear",
                        storeOp: "store",
                    },
                ],
                depthStencilAttachment: {
                    view: (this.depthTexture as GPUTexture).createView(),
                    depthClearValue: 1.0,
                    depthLoadOp: "clear",
                    depthStoreOp: "store",
                },
            });
        }
        else {
            const w = this.canvas.width;
            const h = this.canvas.height;
            this.ensureDepthTexture(w, h);
            renderPass = commandEncoder.beginRenderPass({
                colorAttachments: [
                    {
                        view: textureView,
                        clearValue: clearColor,
                        loadOp: "clear",
                        storeOp: "store",
                    },
                ],
                depthStencilAttachment: {
                    view: (this.depthTexture as GPUTexture).createView(),
                    depthClearValue: 1.0,
                    depthLoadOp: "clear",
                    depthStoreOp: "store",
                },
            });
        }
        let renderedLayers = 0;
        for (const [_key, layer] of this.layers) {
            if (layer && "render" in layer) {
                layer.render(renderPass, renderOptions, commandEncoder);
                renderedLayers++;
            }
        }
        renderPass.end();
        this.device.queue.submit([commandEncoder.finish()]);
    }

    private ensureMsaaTexture(width: number, height: number): void {
        if (this.msaaSampleCount <= 1 || width < 1 || height < 1) {
            return;
        }
        const w = Math.max(1, Math.floor(width));
        const h = Math.max(1, Math.floor(height));
        const needNew = !this.msaaTexture || this.msaaWidth !== w || this.msaaHeight !== h;
        if (needNew) {
            this.msaaTexture?.destroy?.();
            this.msaaTexture = this.device.createTexture({
                label: "MSAA Color Buffer",
                size: { width: w, height: h },
                sampleCount: this.msaaSampleCount,
                format: this.format,
                usage: GPUTextureUsage.RENDER_ATTACHMENT |
                    GPUTextureUsage.COPY_DST,
            });
            this.msaaWidth = w;
            this.msaaHeight = h;
        }
    }

    updateTransform(options: RenderOptions): void {
        const { transform, viewport } = options;
        const data = packUniforms2D(transform.scale, transform.x, transform.y, viewport);
        this.device.queue.writeBuffer(this.uniformBuffer, 0, data.buffer, data.byteOffset, data.byteLength);
    }
}
