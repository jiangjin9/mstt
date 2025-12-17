/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { hexToRgba } from 'src-worker/tools/color';
import type { TextProgram } from '../programs';
import shaders from '../shaders';
import { Layer } from './Layer';

export class TextLayer extends Layer {
    readonly type: string = 'text';
    private textColorDefult: string = '#000000';
    private gpuCapacity: number = 0;
    private nodeCapacity: number = 0;
    private cullWGSize: number = 128;
    private charCount: number = 0;
    private nodeCount: number = 0;
    private textProgram: TextProgram;
    private uniformBuffer: GPUBuffer;
    private uniformBindGroup: GPUBindGroup;
    private widthPipeline?: GPUComputePipeline;
    private cullPipeline?: GPUComputePipeline;
    private finalizePipeline?: GPUComputePipeline;
    private widthBindGroup?: GPUBindGroup;
    private cullBindGroup?: GPUBindGroup;
    private finalizeBindGroup?: GPUBindGroup;
    private glyphTableBuffer?: GPUBuffer;
    private nodeMetaF32Buffer?: GPUBuffer;
    private nodeMetaU32Buffer?: GPUBuffer;
    private charPackedBuffer?: GPUBuffer;
    private gpuInstanceBuffer?: GPUBuffer;
    private gpuCounterBuffer?: GPUBuffer;
    private gpuArgsBuffer?: GPUBuffer;
    private paramBuffer?: GPUBuffer;

    constructor(device: GPUDevice, textProgram: TextProgram, uniformBuffer: GPUBuffer) {
        super(device);
        this.textProgram = textProgram;
        this.uniformBuffer = uniformBuffer;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.textProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
        });
    }

    render(renderPass: GPURenderPassEncoder, data: RenderData, options: RenderOptions): void {
        if (options.transform.scale < 0.65) {
            return;
        }
        if (!this.gpuInstanceBuffer || !this.gpuArgsBuffer) {
            return;
        }
        this.textProgram.drawIndirect({
            renderPass,
            instanceBuffer: this.gpuInstanceBuffer,
            argsBuffer: this.gpuArgsBuffer,
            uniformBindGroup: this.uniformBindGroup
        });
    }

    prepareGPUCull(data: RenderData, style: LayerStyle, options: RenderOptions): void {
        const { nodes, clusters } = data;

        // 把clusters文字兼容过来，一起绘制
        const textList = nodes.concat(clusters.map(cluster => {
            const { id, points: [{ x, y }] } = cluster;
            return {
                id,
                opType: id,
                x,
                y: y - 30,
                height: 30,
                width: id.length * 7,
                dynamic: false, // 为了统一数据格式，没有实际作用
            };
        }));
        if (!this.widthPipeline || !this.cullPipeline || !this.finalizePipeline) { this.buildComputePipeline(); }
        const atlas = this.textProgram.atlas;
        const textColor = (options.theme === 'light' ? style.paint['text-color-light'] : style.paint['text-color-dark']) ?? this.textColorDefult;
        const color = hexToRgba(textColor, style.paint['text-opacity']);
        const nodeMetaF32: number[] = [];
        const nodeMetaU32: number[] = [];
        const charCodes: number[] = [];
        const charNodeIds: number[] = [];
        let nodeId = 0;
        for (let i = 0; i < textList.length; i++) {
            const text = textList[i];
            const label = text.opType === 'subgraph' ? text.id.length <= 20 ? text.id : `${text.id.substring(0, 16)}...` : text.opType ?? '';
            if (label.length === 0) { continue; }
            const cx = text.x + text.width / 2;
            const cy = text.y + text.height / 1.6;
            const offset = charCodes.length;
            for (let k = 0; k < label.length; k++) {
                const code = label.charCodeAt(k);
                charCodes.push(code);
                charNodeIds.push(nodeId);
            }
            const len = charCodes.length - offset;
            if (len === 0) { continue; }
            nodeMetaF32.push(cx, cy, color[0], color[1], color[2], color[3]);
            nodeMetaU32.push(offset >>> 0, len >>> 0);
            nodeId++;
        }
        const nodesWithText = nodeId;
        const charsTotal = charCodes.length;
        if (nodesWithText === 0 || charsTotal === 0) {
            this.charCount = 0;
            return;
        }
        if (!this.glyphTableBuffer) {
            const table = new Float32Array(128 * 10);
            for (let c = 0; c < 128; c++) {
                const g = atlas.getGlyph(c);
                const base = c * 10;
                if (g) {
                    table[base + 0] = g.advance;
                    table[base + 1] = g.bearingX;
                    table[base + 2] = g.bearingY;
                    table[base + 3] = g.width;
                    table[base + 4] = g.height;
                    table[base + 5] = g.uv[0];
                    table[base + 6] = g.uv[1];
                    table[base + 7] = g.uv[2];
                    table[base + 8] = g.uv[3];
                    table[base + 9] = 1.0;
                } else {
                    table.fill(0, base, base + 10);
                }
            }
            this.glyphTableBuffer = this.device.createBuffer({
                label: 'TextLayer GlyphTable',
                size: table.byteLength,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
            this.device.queue.writeBuffer(this.glyphTableBuffer, 0, table);
        }
        if (this.nodeCapacity < nodesWithText || !this.nodeMetaF32Buffer || !this.nodeMetaU32Buffer) {
            this.createOrResizeNodeBuffers(nodesWithText);
        }
        if (this.gpuCapacity < charsTotal || !this.gpuInstanceBuffer) {
            this.createOrResizeCharBuffers(charsTotal);
        }
        const nodeF32 = new Float32Array(this.nodeCapacity * 8);
        for (let i = 0; i < nodesWithText; i++) {
            const o = i * 8;
            const s = i * 6;
            nodeF32[o + 0] = nodeMetaF32[s + 0];
            nodeF32[o + 1] = nodeMetaF32[s + 1];
            nodeF32[o + 2] = nodeMetaF32[s + 2];
            nodeF32[o + 3] = nodeMetaF32[s + 3];
            nodeF32[o + 4] = nodeMetaF32[s + 4];
            nodeF32[o + 5] = nodeMetaF32[s + 5];
            nodeF32[o + 6] = 0;
            nodeF32[o + 7] = 0;
        }
        this.device.queue.writeBuffer(this.nodeMetaF32Buffer!, 0, nodeF32);
        this.device.queue.writeBuffer(this.nodeMetaU32Buffer!, 0, new Uint32Array(nodeMetaU32));
        const packed = new Uint32Array(charsTotal * 2);
        for (let i = 0; i < charsTotal; i++) {
            packed[i * 2 + 0] = charCodes[i] >>> 0;
            packed[i * 2 + 1] = charNodeIds[i] >>> 0;
        }
        this.device.queue.writeBuffer(this.charPackedBuffer!, 0, packed);
        this.charCount = charsTotal;
        this.nodeCount = nodesWithText;
        if (!this.paramBuffer) {
            this.paramBuffer = this.device.createBuffer({
                label: 'TextLayer Params',
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        const params = new Uint32Array([this.nodeCount >>> 0, this.charCount >>> 0, 0, 0]);
        this.device.queue.writeBuffer(this.paramBuffer, 0, params);

        this.widthBindGroup = this.device.createBindGroup({
            layout: this.widthPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 1, resource: { buffer: this.glyphTableBuffer } },
                { binding: 2, resource: { buffer: this.nodeMetaF32Buffer! } },
                { binding: 3, resource: { buffer: this.nodeMetaU32Buffer! } },
                { binding: 5, resource: { buffer: this.charPackedBuffer! } },
                { binding: 9, resource: { buffer: this.paramBuffer } }
            ]
        });
        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.glyphTableBuffer } },
                { binding: 2, resource: { buffer: this.nodeMetaF32Buffer! } },
                { binding: 3, resource: { buffer: this.nodeMetaU32Buffer! } },
                { binding: 5, resource: { buffer: this.charPackedBuffer! } },
                { binding: 7, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 8, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 9, resource: { buffer: this.paramBuffer } }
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
        if (!this.widthPipeline || !this.cullPipeline || !this.finalizePipeline || !this.cullBindGroup) {
            return;
        }
        const args = new Uint32Array(4);
        args[0] = 6;
        args[1] = 0;
        args[2] = 0;
        args[3] = 0;
        const zero = new Uint32Array([0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero);
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, args);
        const pass1 = commandEncoder.beginComputePass();
        pass1.setPipeline(this.widthPipeline);
        pass1.setBindGroup(0, this.widthBindGroup);
        const groupsNodes = Math.ceil(Math.max(1, this.nodeCount) / this.cullWGSize);
        pass1.dispatchWorkgroups(groupsNodes);
        pass1.end();
        const pass2 = commandEncoder.beginComputePass();
        pass2.setPipeline(this.cullPipeline);
        pass2.setBindGroup(0, this.cullBindGroup);
        const groupsChars = Math.ceil(Math.max(1, this.charCount) / this.cullWGSize);
        pass2.dispatchWorkgroups(groupsChars);
        pass2.end();
        const finalize = commandEncoder.beginComputePass();
        finalize.setPipeline(this.finalizePipeline);
        finalize.setBindGroup(0, this.finalizeBindGroup);
        finalize.dispatchWorkgroups(1);
        finalize.end();
    }

    private createOrResizeNodeBuffers(capacity: number): void {
        const f32Bytes = capacity * 8 * 4;
        const u32Bytes = capacity * 2 * 4;
        if (!this.nodeMetaF32Buffer || this.nodeCapacity < capacity) {
            this.nodeMetaF32Buffer?.destroy();
            this.nodeMetaF32Buffer = this.device.createBuffer({
                label: 'TextLayer NodeMetaF32',
                size: f32Bytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        if (!this.nodeMetaU32Buffer || this.nodeCapacity < capacity) {
            this.nodeMetaU32Buffer?.destroy();
            this.nodeMetaU32Buffer = this.device.createBuffer({
                label: 'TextLayer NodeMetaU32',
                size: u32Bytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        this.nodeCapacity = capacity;
    }

    private createOrResizeCharBuffers(capacity: number): void {
        const outBytes = capacity * 12 * 4;
        if (!this.charPackedBuffer || this.gpuCapacity < capacity) {
            this.charPackedBuffer?.destroy();
            this.charPackedBuffer = this.device.createBuffer({
                label: 'TextLayer CharPacked',
                size: capacity * 8,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
            this.gpuInstanceBuffer?.destroy();
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: 'TextLayer Instance',
                size: outBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
            });
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: 'TextLayer Counter',
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            });
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: 'TextLayer IndirectArgs',
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
            });
        }
        this.gpuCapacity = capacity;
    }

    private buildComputePipeline(): void {
        const widthWGSL = shaders.textWidth.replace('WORKGROUP_SIZE', this.cullWGSize.toString());
        const cullWGSL = shaders.textCull.replace('WORKGROUP_SIZE', this.cullWGSize.toString());
        const finalizeWGSL = shaders.textFinalize;

        this.widthPipeline = this.device.createComputePipeline({
            label: 'TextLayer Width Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: widthWGSL }),
                entryPoint: 'width_pass'
            }
        });
        this.cullPipeline = this.device.createComputePipeline({
            label: 'TextLayer LayoutCull Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: cullWGSL }),
                entryPoint: 'layout_cull'
            }
        });
        this.finalizePipeline = this.device.createComputePipeline({
            label: 'TextLayer Finalize Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: finalizeWGSL }),
                entryPoint: 'set_args'
            }
        });
    }
}
