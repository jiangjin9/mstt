/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export abstract class Layer {
    protected constructor(protected device: GPUDevice) { }
    abstract render(renderPass: GPURenderPassEncoder, data: RenderData, options: RenderOptions): void
    abstract prepareGPUCull(data: RenderData, style: LayerStyle, options: RenderOptions): void
    abstract executeGPUCull(commandEncoder: GPUCommandEncoder): void
}
