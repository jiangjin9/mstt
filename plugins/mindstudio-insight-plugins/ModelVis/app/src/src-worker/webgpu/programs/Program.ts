/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export abstract class Program {
    protected device: GPUDevice;
    protected format: GPUTextureFormat;
    public uniformBindGroupLayout: GPUBindGroupLayout;
    protected renderPipeline!: GPURenderPipeline;

    protected constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout) {
        this.device = device;
        this.format = format;
        this.uniformBindGroupLayout = uniformBindGroupLayout;
    }

    abstract initialize(): Promise<void>;

    abstract drawIndirect(params: any): void;

    protected createShaderModule(label: string, code: string): GPUShaderModule {
        return this.device.createShaderModule({ label, code });
    }

    protected createVertexBuffer(size: number, label: string): GPUBuffer {
        return this.device.createBuffer({
            label,
            size,
            usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST
        });
    }

    destroy() {

    }
}
