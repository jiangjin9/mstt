/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

type DrawIndirectParams = {
    renderPass: GPURenderPassEncoder
    instanceBuffer: GPUBuffer
    argsBuffer: GPUBuffer
    uniformBindGroup: GPUBindGroup
    additionalBindGroups?: GPUBindGroup[]
}

export abstract class Program {
    protected device: GPUDevice;
    protected format: GPUTextureFormat;
    protected renderPipeline!: GPURenderPipeline;
    public uniformBindGroupLayout: GPUBindGroupLayout;

    protected constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout) {
        this.device = device;
        this.format = format;
        this.uniformBindGroupLayout = uniformBindGroupLayout;
    }

    abstract initialize(): void

    drawIndirect({ renderPass, instanceBuffer, argsBuffer, uniformBindGroup, additionalBindGroups = [] }: DrawIndirectParams): void {
        renderPass.setPipeline(this.renderPipeline);
        renderPass.setVertexBuffer(0, instanceBuffer);
        renderPass.setBindGroup(0, uniformBindGroup);
        additionalBindGroups.forEach((group, index) => renderPass.setBindGroup(index + 1, group));
        renderPass.drawIndirect(argsBuffer, 0);
    }

    protected createShaderModule = (label: string, code: string): GPUShaderModule =>
        this.device.createShaderModule({ label, code });

    protected createVertexBuffer = (size: number, label: string): GPUBuffer =>
        this.device.createBuffer({
            label,
            size,
            usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST
        });
}
