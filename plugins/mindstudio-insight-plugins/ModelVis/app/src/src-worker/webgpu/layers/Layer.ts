
export abstract class Layer {
    protected constructor(protected device: GPUDevice) { }
    abstract render(renderPass: GPURenderPassEncoder, data: RenderData, options: RenderOptions): void
    abstract prepareGPUCull(data: RenderData, style: LayerStyle, options: RenderOptions): void
    abstract executeGPUCull(commandEncoder: GPUCommandEncoder): void
}
