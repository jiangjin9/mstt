/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import ProgramManager from './ProgramManager';
import { EdgeLayer, type Layer, NodeLayer, TextLayer, PolygonLayer } from './layers';

class Painter {
    private device!: GPUDevice;
    private context!: GPUCanvasContext;
    private canvas: OffscreenCanvas;
    private programManager!: ProgramManager;
    private uniformBuffer!: GPUBuffer;
    private format!: GPUTextureFormat;
    private msaaTexture: GPUTexture | null = null;
    private msaaSampleCount = 4;
    private msaaWidth = 0;
    private msaaHeight = 0;
    private depthTexture: GPUTexture | null = null;
    private depthWidth = 0;
    private depthHeight = 0;
    layers: Map<string, Layer> = new Map();

    constructor(canvas: OffscreenCanvas) {
        this.canvas = canvas;
    }

    private ensureDepthTexture(width: number, height: number): void {
        const w = Math.max(1, Math.floor(width));
        const h = Math.max(1, Math.floor(height));
        const needNew = !this.depthTexture || this.depthWidth !== w || this.depthHeight !== h;
        if (!needNew) { return; }

        this.depthTexture?.destroy();
        this.depthTexture = this.device.createTexture({
            label: 'Depth Buffer',
            size: { width: w, height: h },
            sampleCount: this.msaaSampleCount,
            format: 'depth24plus',
            usage: GPUTextureUsage.RENDER_ATTACHMENT
        });
        this.depthWidth = w;
        this.depthHeight = h;
    }

    async initialize(): Promise<void> {
        const adapter = (await navigator.gpu.requestAdapter())!;
        this.device = await adapter.requestDevice({
            requiredLimits: {
                maxStorageBufferBindingSize: adapter.limits.maxStorageBufferBindingSize
            }
        });
        this.context = this.canvas.getContext('webgpu')!;
        this.format = navigator.gpu.getPreferredCanvasFormat();
        this.context.configure({
            device: this.device,
            format: this.format,
            alphaMode: 'premultiplied'
        });
        this.programManager = new ProgramManager(this.device, this.format, this.msaaSampleCount);
        await this.programManager.initialize();
        this.uniformBuffer = this.device.createBuffer({
            size: 64,
            usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST
        });
        this.initializeLayers();
    }

    private initializeLayers(): void {
        this.layers.set(
            'edges',
            new EdgeLayer(this.device, this.programManager.edgeProgram, this.uniformBuffer,
                { type: 'edges' })
        );
        this.layers.set(
            'highlightEdges',
            new EdgeLayer(this.device, this.programManager.highlightEdgeProgram, this.uniformBuffer, { type: 'highlightEdges' })
        );
        this.layers.set(
            'nodes',
            new NodeLayer(this.device, this.programManager.nodeProgram, this.uniformBuffer, { type: 'nodes' })
        );
        this.layers.set(
            'highlightNodes',
            new NodeLayer(this.device, this.programManager.highlightNodeProgram, this.uniformBuffer, { type: 'highlightNodes' })
        );
        this.layers.set(
            'node-labels',
            new TextLayer(this.device, this.programManager.textProgram, this.uniformBuffer)
        );
        this.layers.set(
            'cluster',
            new PolygonLayer(this.device, this.programManager.clusterProgram, this.uniformBuffer,
                { type: 'clusters' })
        );
        this.layers.set(
            'fsg',
            new PolygonLayer(this.device, this.programManager.fsgProgram, this.uniformBuffer,
                { type: 'fsg' })
        );

    }

    render(style: GraphStyle, data: RenderData, options: RenderOptions, updataList: string[] = []): void {
        this.updateTransform(options);
        const clearColor = { r: 0, g: 0, b: 0, a: 0 } as GPUColor;
        const commandEncoder = this.device.createCommandEncoder();
        const textureView = this.context.getCurrentTexture().createView();
        for (const layerStyle of style.layers) {
            if (!updataList.includes(layerStyle.id)) {
                continue;
            }
            const layer = this.layers.get(layerStyle.id);
            if (layer && 'prepareGPUCull' in layer) { (layer as any).prepareGPUCull(data, layerStyle, options); }
        }

        for (const layerStyle of style.layers) {
            const layer = this.layers.get(layerStyle.id);
            if (layer && 'executeGPUCull' in layer) { (layer as any).executeGPUCull(commandEncoder); }
        }

        const renderPass =
            this.msaaSampleCount > 1
                ? this.createMsaaRenderPass(commandEncoder, textureView, clearColor)
                : this.createStandardRenderPass(commandEncoder, textureView, clearColor);

        for (const layerStyle of style.layers) {
            const layer = this.layers.get(layerStyle.id);
            layer?.render(renderPass, data, options);
        }

        renderPass.end();
        this.device.queue.submit([commandEncoder.finish()]);
    }

    private createMsaaRenderPass(commandEncoder: GPUCommandEncoder, textureView: GPUTextureView, clearColor: GPUColor): GPURenderPassEncoder {
        const msaaWidth = this.canvas.width;
        const msaaHeight = this.canvas.height;
        this.ensureMsaaTexture(msaaWidth, msaaHeight);
        this.ensureDepthTexture(msaaWidth, msaaHeight);
        return commandEncoder.beginRenderPass({
            colorAttachments: [
                {
                    view: this.msaaTexture!.createView(),
                    resolveTarget: textureView,
                    clearValue: clearColor,
                    loadOp: 'clear',
                    storeOp: 'store'
                }
            ],
            depthStencilAttachment: {
                view: this.depthTexture!.createView(),
                depthClearValue: 1.0,
                depthLoadOp: 'clear',
                depthStoreOp: 'store'
            }
        });
    }

    private createStandardRenderPass(commandEncoder: GPUCommandEncoder, textureView: GPUTextureView, clearColor: GPUColor): GPURenderPassEncoder {
        const w = this.canvas.width;
        const h = this.canvas.height;
        this.ensureDepthTexture(w, h);
        return commandEncoder.beginRenderPass({
            colorAttachments: [
                {
                    view: textureView,
                    clearValue: clearColor,
                    loadOp: 'clear',
                    storeOp: 'store'
                }
            ],
            depthStencilAttachment: {
                view: this.depthTexture!.createView(),
                depthClearValue: 1.0,
                depthLoadOp: 'clear',
                depthStoreOp: 'store'
            }
        });
    }

    private ensureMsaaTexture(width: number, height: number): void {
        if (this.msaaSampleCount <= 1) {
            return;
        }

        const w = Math.max(1, Math.floor(width));
        const h = Math.max(1, Math.floor(height));
        const needNew = !this.msaaTexture || this.msaaWidth !== w || this.msaaHeight !== h;
        if (!needNew) {
            return;
        }

        this.msaaTexture?.destroy();
        this.msaaTexture = this.device.createTexture({
            label: 'MSAA Color Buffer',
            size: { width: w, height: h },
            sampleCount: this.msaaSampleCount,
            format: this.format,
            usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_DST
        });
        this.msaaWidth = w;
        this.msaaHeight = h;
    }

    private updateTransform(options: RenderOptions): void {
        const {
            transform: { scale, x, y },
            viewport
        } = options;
        const data = new Float32Array([
            scale, 0, 0, 0,
            0, scale, 0, 0,
            x, y, 1, 0,
            viewport.width, viewport.height, 0, 0
        ]);
        this.device.queue.writeBuffer(this.uniformBuffer, 0, data);
    }
}

export default Painter;
