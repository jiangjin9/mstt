export abstract class Program {
    protected device: GPUDevice;
    protected format: GPUTextureFormat;
    public uniformBindGroupLayout: GPUBindGroupLayout;
    protected renderPipeline!: GPURenderPipeline;
    protected vertexBuffer!: GPUBuffer;
    protected constructor(device: GPUDevice, format: GPUTextureFormat, uniformBindGroupLayout: GPUBindGroupLayout) {
        this.device = device;
        this.format = format;
        this.uniformBindGroupLayout = uniformBindGroupLayout;
    }
    abstract initialize(): Promise<void>;
    abstract drawIndirect(params: any): void;
    protected createShaderModule(label: string, code: string): GPUShaderModule {
        return this.device.createShaderModule({
            label,
            code
        });
    }
    protected createVertexBuffer(size: number, label: string): GPUBuffer {
        return this.device.createBuffer({
            label,
            size,
            usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST
        });
    }
    destroy() {
        this.vertexBuffer?.destroy();
    }
}
