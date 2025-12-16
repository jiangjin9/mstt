/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { bezierSegmentsFromPoints } from 'src-worker/tools/edge';
import type { EdgeProgram } from '../programs';
import shaders from '../shaders';
import { Layer } from './Layer';
import { hexToRgba } from 'src-worker/tools/color';

export class EdgeLayer extends Layer {
    readonly type: string = 'edges';
    private edgeColorDefult: string = '#000000';
    private edgeWidthDefult: number = 1;
    private gpuCapacity: number = 0;
    private cullWGSize: number = 128;
    private indexCount: number = 0;
    private uniformBindGroup: GPUBindGroup;
    private edgeDataBuffer?: GPUBuffer;
    private gpuInstanceBuffer?: GPUBuffer;
    private gpuCounterBuffer?: GPUBuffer;
    private gpuArgsBuffer?: GPUBuffer;
    private cullPipeline?: GPUComputePipeline;
    private finalizePipeline?: GPUComputePipeline;
    private cullBindGroup?: GPUBindGroup;
    private finalizeBindGroup?: GPUBindGroup;
    private edgeProgram: EdgeProgram;
    private uniformBuffer: GPUBuffer;

    constructor(device: GPUDevice, edgeProgram: EdgeProgram, uniformBuffer: GPUBuffer, edgeOption: PolygonOption) {
        super(device);
        this.type = edgeOption.type;
        this.edgeProgram = edgeProgram;
        this.uniformBuffer = uniformBuffer;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.edgeProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
        });
    }

    render(renderPass: GPURenderPassEncoder, data: RenderData, options: RenderOptions): void {
        if (options.transform.scale < 0.4) {
            return;
        }
        if (this.gpuInstanceBuffer && this.gpuArgsBuffer) {
            this.edgeProgram.drawIndirect({
                renderPass,
                instanceBuffer: this.gpuInstanceBuffer,
                argsBuffer: this.gpuArgsBuffer,
                uniformBindGroup: this.uniformBindGroup
            });
        }
    }

    prepareGPUCull(data: RenderData, style: LayerStyle, options: RenderOptions): void {
        const edges = data[this.type] ?? [];
        if (options.transform.scale < 0.4) {
            return;
        }
        const allSegments: Segment[] = [];
        edges.forEach((edge: RenderEdge) => {
            const segments = bezierSegmentsFromPoints(edge.points);
            allSegments.push(...segments, {
                ...segments[segments.length - 1],
                kind: 1,
            });
        });

        this.indexCount = Math.max(1, allSegments.length);
        if (!this.gpuInstanceBuffer || this.gpuCapacity < this.indexCount) { this.createOrResizeGpuBuffers(this.indexCount); }
        if (!this.cullPipeline || !this.finalizePipeline) { this.buildComputePipelines(); }

        const packed = new Float32Array(this.indexCount * 14);
        const c = hexToRgba(style.paint['edge-color'] ?? this.edgeColorDefult);
        const edgeWidth = style.paint['edge-width'] ?? this.edgeWidthDefult;
        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i];
            const o = i * 14;
            packed[o + 0] = curve.p0.x;
            packed[o + 1] = curve.p0.y;
            packed[o + 2] = curve.c1.x;
            packed[o + 3] = curve.c1.y;
            packed[o + 4] = curve.c2.x;
            packed[o + 5] = curve.c2.y;
            packed[o + 6] = curve.p1.x;
            packed[o + 7] = curve.p1.y;
            packed[o + 8] = c[0];
            packed[o + 9] = c[1];
            packed[o + 10] = c[2];
            packed[o + 11] = c[3];
            packed[o + 12] = edgeWidth;
            packed[o + 13] = curve.kind;
        }

        this.device.queue.writeBuffer(this.edgeDataBuffer!, 0, packed);
        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.edgeDataBuffer! } },
                { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
            ]
        });
        this.finalizeBindGroup = this.device.createBindGroup({
            layout: this.finalizePipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
            ]
        });
    }

    executeGPUCull(commandEncoder: GPUCommandEncoder): void {
        if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline) {
            return;
        }
        const u32 = new Uint32Array(4);
        u32[0] = 128;
        u32[1] = 0;
        u32[2] = this.indexCount >>> 0;
        u32[3] = 0;
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32);
        const pass = commandEncoder.beginComputePass();
        pass.setPipeline(this.cullPipeline);
        pass.setBindGroup(0, this.cullBindGroup);
        const WG = this.cullWGSize;
        const workgroups = Math.ceil(Math.max(1, this.gpuCapacity) / WG);
        pass.dispatchWorkgroups(workgroups);
        pass.end();
        const finalize = commandEncoder.beginComputePass();
        finalize.setPipeline(this.finalizePipeline);
        finalize.setBindGroup(0, this.finalizeBindGroup);
        finalize.dispatchWorkgroups(1);
        finalize.end();
    }

    private createOrResizeGpuBuffers(capacity: number): void {
        const inBytes = capacity * 14 * 4;
        if (!this.edgeDataBuffer || this.gpuCapacity < capacity) {
            this.edgeDataBuffer?.destroy();
            this.edgeDataBuffer = this.device.createBuffer({
                label: 'EdgeLayer EdgeData',
                size: inBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        const instanceBytes = capacity * 14 * 4;
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
            this.gpuInstanceBuffer?.destroy();
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: 'EdgeLayer InstanceBuffer',
                size: instanceBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
            });
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: 'EdgeLayer Counter',
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: 'EdgeLayer IndirectArgs',
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
            });
        }
        this.gpuCapacity = capacity;
    }

    private buildComputePipelines(): void {
        const cullWGSL = shaders.edgeCull.replace('WORKGROUP_SIZE', this.cullWGSize.toString());
        const finalizeWGSL = shaders.edgeFinalize;

        this.cullPipeline = this.device.createComputePipeline({
            label: 'EdgeLayer Cull Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: cullWGSL }),
                entryPoint: 'cull'
            }
        });
        this.finalizePipeline = this.device.createComputePipeline({
            label: 'EdgeLayer Finalize Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: finalizeWGSL }),
                entryPoint: 'set_args'
            }
        });
    }
}
