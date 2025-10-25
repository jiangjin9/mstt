import type { LayerStyle } from "../../shared"

export abstract class Layer {

    protected constructor(protected device: GPUDevice) { }

    abstract render(renderPass: GPURenderPassEncoder, data: RenderDate, options: RenderOptions): void
    abstract prepareGPUCull(data: RenderDate, style: LayerStyle, options: RenderOptions): void
    abstract executeGPUCull(commandEncoder: GPUCommandEncoder): void
}
