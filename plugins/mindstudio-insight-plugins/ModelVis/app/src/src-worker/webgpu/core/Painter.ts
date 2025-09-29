import { GraphStyle, RenderOptions, LayerData } from "../types";
import { ProgramManager } from "./ProgramManager";
import { Layer } from "../layers/Layer";
import { NodeLayer } from "../layers/NodeLayer";
import { EdgeLayer } from "../layers/EdgeLayer";
import { TextLayer } from "../layers/TextLayer";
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
    private ensureDepthTexture(width: number, height: number) {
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
    async initialize() {
        const adapter = await navigator.gpu.requestAdapter();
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
        // await (document as any).fonts.load("48px 'JetBrains Mono'");
        // await (document as any).fonts.ready;
        this.programManager = new ProgramManager(this.device, this.format, this.msaaSampleCount);
        await this.programManager.initialize();
        this.uniformBuffer = this.device.createBuffer({
            size: 64,
            usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
        });
        await this.initializeLayers();
    }

    private async initializeLayers() {
        this.layers.set("edges", new EdgeLayer(this.device, this.programManager.edgeProgram, this.uniformBuffer));
        const nodeLayer = new NodeLayer(this.device, this.programManager.nodeProgram, this.uniformBuffer);
        this.layers.set("nodes", nodeLayer);
        this.layers.set("node-labels", new TextLayer(this.device, this.programManager.textProgram, this.uniformBuffer));
    }

    render(style: GraphStyle, data: LayerData, options: RenderOptions) {
        this.updateTransform(options);
        let clearColor = { r: 0, g: 0, b: 0, a: 0 } as GPUColor;
        const commandEncoder = this.device.createCommandEncoder();
        const textureView = this.context.getCurrentTexture().createView();
        const renderOptions = {
            ...options,
            uniformBuffer: this.uniformBuffer,
        };
        for (const layerStyle of style.layers) {
            // if (layerStyle.type==="text") continue
            const layer = this.layers.get(layerStyle.id);
            if (layer && "prepareGPUCull" in layer) {
                (layer as any).prepareGPUCull(data, layerStyle, renderOptions);
            }
        }
        for (const layerStyle of style.layers) {
            const layer = this.layers.get(layerStyle.id);
            if (layer && "executeGPUCull" in layer) {
                (layer as any).executeGPUCull(commandEncoder);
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
        for (const layerStyle of style.layers) {
            const layer = this.layers.get(layerStyle.id);
            if (layer) {
                layer.render(renderPass, data, layerStyle, renderOptions, commandEncoder);
                renderedLayers++;
            }
        }
        renderPass.end();
        this.device.queue.submit([commandEncoder.finish()]);
    }
    private ensureMsaaTexture(width: number, height: number) {
        if (this.msaaSampleCount <= 1) {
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
    updateTransform(options: RenderOptions) {
        const { transform, viewport } = options;
        const data = packUniforms2D(transform.scale, transform.x, transform.y, viewport);
        this.device.queue.writeBuffer(this.uniformBuffer, 0, data.buffer, data.byteOffset, data.byteLength);
    }
}
