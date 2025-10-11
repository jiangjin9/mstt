/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export abstract class Layer {

    abstract render(renderPass: GPURenderPassEncoder, options: RenderOptions, commandEncoder?: GPUCommandEncoder): void;
    abstract prepareGPUCull(data: RenderDate, options: RenderOptions): void;
    abstract executeGPUCull(commandEncoder: GPUCommandEncoder): void;

    constructor(protected device: GPUDevice) { }

    protected parseColor(hex: string, opacity: number = 1): [number, number, number, number] {
        if (hex.length !== 7 && hex[0] !== "#") {
            return [0.5, 0.5, 0.5, 1];
        }
        const r = parseInt(hex.slice(1, 3), 16) / 255;
        const g = parseInt(hex.slice(3, 5), 16) / 255;
        const b = parseInt(hex.slice(5, 7), 16) / 255;
        return [r, g, b, opacity];
    }

    destroy?(): void;
}
