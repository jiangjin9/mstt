/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { NodeProgram } from "../programs/NodeProgram";
import { EdgeProgram } from "../programs/EdgeProgram";
import { TextProgram } from "../programs/TextProgram";
import { PolygonProgram } from "../programs/PolygonProgram";
import { GlyphAtlas } from "../text/GlyphAtlas";
export class ProgramManager {
    private device: GPUDevice;
    private format: GPUTextureFormat;
    private sampleCount: number;
    public nodeProgram!: NodeProgram;
    public edgeProgram!: EdgeProgram;
    public textProgram!: TextProgram;
    public clusterProgram!: PolygonProgram;
    public fsgProgram!: PolygonProgram;
    public highlightNodeProgram!: NodeProgram;
    public highlightEdgeProgram!: EdgeProgram;
    private uniformBindGroupLayout!: GPUBindGroupLayout;

    constructor(device: GPUDevice, format: GPUTextureFormat, sampleCount: number = 4) {
        this.device = device;
        this.format = format;
        this.sampleCount = sampleCount;
    }

    async initialize(): Promise<void> {
        this.createUniformBindGroupLayout();
        this.nodeProgram = new NodeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.nodeProgram.initialize();
        this.edgeProgram = new EdgeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.edgeProgram.initialize();
        const atlas = new GlyphAtlas(this.device);
        await atlas.useAtlas();
        this.textProgram = new TextProgram(this.device, this.format, this.uniformBindGroupLayout, atlas, this.sampleCount);
        await this.textProgram.initialize();
        this.clusterProgram = new PolygonProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.clusterProgram.initialize();
        this.fsgProgram = new PolygonProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.fsgProgram.initialize();
        this.highlightNodeProgram = new NodeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.highlightNodeProgram.initialize();
        this.highlightEdgeProgram = new EdgeProgram(this.device, this.format, this.uniformBindGroupLayout, this.sampleCount);
        await this.highlightEdgeProgram.initialize();
    }

    private createUniformBindGroupLayout(): void {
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

    getUniformBindGroupLayout(): GPUBindGroupLayout {
        return this.uniformBindGroupLayout;
    }

    destroy(): void {
        this.nodeProgram?.destroy();
        this.edgeProgram?.destroy();
        this.textProgram?.destroy();
        this.clusterProgram?.destroy();
        this.fsgProgram?.destroy();
        this.highlightNodeProgram?.destroy();
        this.highlightEdgeProgram?.destroy();
    }
}
