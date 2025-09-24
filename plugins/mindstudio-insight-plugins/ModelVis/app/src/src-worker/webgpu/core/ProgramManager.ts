import { NodeProgram } from "../programs/NodeProgram";
import { EdgeProgram } from "../programs/EdgeProgram";
import { TextProgram } from "../programs/TextProgram.ts";
import { GlyphAtlas } from "../text/GlyphAtlas";
export class ProgramManager {
    private device: GPUDevice;
    private format: GPUTextureFormat;
    private sampleCount: number;
    public nodeProgram!: NodeProgram;
    public edgeProgram!: EdgeProgram;
    public textProgram!: TextProgram;
    private uniformBindGroupLayout!: GPUBindGroupLayout;

    constructor(device: GPUDevice, format: GPUTextureFormat, sampleCount: number = 4) {
        this.device = device;
        this.format = format;
        this.sampleCount = sampleCount;
    }

    async initialize() {
        this.createUniformBindGroupLayout();
        this.nodeProgram = new NodeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.nodeProgram.initialize();
        this.edgeProgram = new EdgeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.edgeProgram.initialize();
        // await (document as any).fonts.load('normal 48px "JetBrains Mono"');
        // await (document as any).fonts.ready;
        const atlas = new GlyphAtlas(this.device);
        await atlas.useAtlas();
        this.textProgram = new TextProgram(this.device, this.format, this.uniformBindGroupLayout, atlas, this.sampleCount);
        await this.textProgram.initialize();
    }

    private createUniformBindGroupLayout() {
        this.uniformBindGroupLayout = this.device.createBindGroupLayout({
            label: "Uniform Bind Group Layout",
            entries: [
                {
                    binding: 0,
                    visibility: GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT,
                    buffer: {
                        type: "uniform",
                    },
                },
            ],
        });
    }
    getProgram(type: "node" | "edge" | "text") {
        switch (type) {
            case "node":
                return this.nodeProgram;
            case "edge":
                return this.edgeProgram;
            case "text":
                return this.textProgram;
            default:
                throw new Error(`Unknown program type: ${type}`);
        }
    }
    getUniformBindGroupLayout(): GPUBindGroupLayout {
        return this.uniformBindGroupLayout;
    }
    destroy() {
        this.nodeProgram?.destroy();
        this.edgeProgram?.destroy();
        this.textProgram?.destroy();
    }
}
