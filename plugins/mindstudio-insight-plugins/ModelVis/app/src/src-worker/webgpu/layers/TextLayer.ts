/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Layer } from "./Layer";
import { TextProgram } from "../programs/TextProgram";
export class TextLayer extends Layer {
    readonly type = "text";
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
    private gpuCapacity: number = 0;
    private nodeCapacity: number = 0;
    private cullWGSize = 128;
    private charCount: number = 0;
    private nodeCount: number = 0;
    private paramBuffer?: GPUBuffer;

    constructor(device: GPUDevice, textProgram: TextProgram, uniformBuffer: GPUBuffer) {
        super(device);
        this.textProgram = textProgram;
        this.uniformBuffer = uniformBuffer;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.textProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }],
        });
    }

    render(renderPass: GPURenderPassEncoder, options: RenderOptions): void {
        if (options.transform.scale < 0.7) {
            return;
        }
        if (this.gpuInstanceBuffer === undefined || this.gpuArgsBuffer === undefined) {
            return;
        }

        this.textProgram.drawIndirect({
            renderPass,
            instanceBuffer: this.gpuInstanceBuffer,
            argsBuffer: this.gpuArgsBuffer,
            uniformBindGroup: this.uniformBindGroup,
        });
    }

    prepareGPUCull(data: RenderData, options: RenderOptions): void {
        const { nodes, clusters } = data;

        // 把clusters文字兼容过来，一起绘制
        const textList = nodes.concat(clusters.map(cluster => {
            const { id, opType, points: [{ x, y }] } = cluster
            return {
                id,
                opType,
                x,
                y: y - 30,
                height: 30,
                width: opType.length * 10,
                dynamic: false, // 为了统一数据格式，没有实际作用
            }
        }));

        if (!this.widthPipeline || !this.cullPipeline || !this.finalizePipeline) {
            this.buildComputePipeline();
        }
        const atlas = this.textProgram.getAtlas();
        const color = this.parseColor(options.theme === "light" ? "#000000" : "#ffffff");
        const nodeMetaF32: number[] = [];
        const nodeMetaU32: number[] = [];
        const charCodes: number[] = [];
        const charNodeIds: number[] = [];
        let nodeId = 0;
        textList.forEach(text => {
            const label = text.opType === "subgraph"
                ? text.id.toString().substring(0, 10)
                : text.opType.substring(0, 10) ?? "";
            if (label.length === 0) {
                return;
            }
            const cx = text.x + text.width / 2;
            const cy = text.y + text.height / 1.6;
            const offset = charCodes.length;
            for (let i = 0; i < label.length; i++) {
                const code = label.charCodeAt(i);
                charCodes.push(code);
                charNodeIds.push(nodeId);
            }
            const len = charCodes.length - offset;
            if (len === 0) {
                return;
            }
            nodeMetaF32.push(cx, cy, color[0], color[1], color[2], color[3]);
            nodeMetaU32.push(offset >>> 0, len >>> 0);
            nodeId++;
        })
        const nodesWithText = nodeId;
        const charsTotal = charCodes.length;
        if (nodesWithText === 0 || charsTotal === 0) {
            this.charCount = 0;
            return;
        }
        if (!this.glyphTableBuffer) {
            const table = new Float32Array(128 * 10);
            for (let i = 0; i < 128; i++) {
                const glyph = atlas.getGlyph(i);
                const base = i * 10;
                if (glyph) {
                    table[base + 0] = glyph.advance;
                    table[base + 1] = glyph.bearingX;
                    table[base + 2] = glyph.bearingY;
                    table[base + 3] = glyph.width;
                    table[base + 4] = glyph.height;
                    table[base + 5] = glyph.uv[0];
                    table[base + 6] = glyph.uv[1];
                    table[base + 7] = glyph.uv[2];
                    table[base + 8] = glyph.uv[3];
                    table[base + 9] = 1.0;
                }
                else {
                    table.fill(0, base, base + 10);
                }
            }
            this.glyphTableBuffer = this.device.createBuffer({
                label: "TextLayer GlyphTable",
                size: table.byteLength,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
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
            const base = i * 8;
            const start = i * 6;
            nodeF32[base + 0] = nodeMetaF32[start + 0];
            nodeF32[base + 1] = nodeMetaF32[start + 1];
            nodeF32[base + 2] = nodeMetaF32[start + 2];
            nodeF32[base + 3] = nodeMetaF32[start + 3];
            nodeF32[base + 4] = nodeMetaF32[start + 4];
            nodeF32[base + 5] = nodeMetaF32[start + 5];
            nodeF32[base + 6] = 0;
            nodeF32[base + 7] = 0;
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
                label: "TextLayer Params",
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        const params = new Uint32Array([this.nodeCount >>> 0, this.charCount >>> 0, 0, 0]);
        this.device.queue.writeBuffer(this.paramBuffer, 0, params);
        const args = new Uint32Array([6, 0, 0, 0]);
        const zero = new Uint32Array([0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero);
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, args);
        const widthLayout = this.widthPipeline!.getBindGroupLayout(0);
        this.widthBindGroup = this.device.createBindGroup({
            layout: widthLayout,
            entries: [
                { binding: 1, resource: { buffer: this.glyphTableBuffer! } },
                { binding: 2, resource: { buffer: this.nodeMetaF32Buffer! } },
                { binding: 3, resource: { buffer: this.nodeMetaU32Buffer! } },
                { binding: 5, resource: { buffer: this.charPackedBuffer! } },
                { binding: 9, resource: { buffer: this.paramBuffer! } },
            ],
        });
        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.glyphTableBuffer! } },
                { binding: 2, resource: { buffer: this.nodeMetaF32Buffer! } },
                { binding: 3, resource: { buffer: this.nodeMetaU32Buffer! } },
                { binding: 5, resource: { buffer: this.charPackedBuffer! } },
                { binding: 7, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 8, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 9, resource: { buffer: this.paramBuffer! } },
            ],
        });
        this.finalizeBindGroup = this.device.createBindGroup({
            layout: this.finalizePipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } },
            ],
        });
    }

    executeGPUCull(commandEncoder: GPUCommandEncoder): void {
        if (!this.widthPipeline || !this.cullPipeline || !this.finalizePipeline || !this.cullBindGroup) {
            return;
        }

        const args = new Uint32Array([6, 0, 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, args.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, args);

        const pass1 = commandEncoder.beginComputePass();
        pass1.setPipeline(this.widthPipeline);
        pass1.setBindGroup(0, this.widthBindGroup!);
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
        finalize.setBindGroup(0, this.finalizeBindGroup!);
        finalize.dispatchWorkgroups(1);
        finalize.end();
    }

    private createOrResizeNodeBuffers(capacity: number): void {
        const f32Bytes = capacity * 8 * 4;
        const u32Bytes = capacity * 2 * 4;
        if (!this.nodeMetaF32Buffer || this.nodeCapacity < capacity) {
            this.nodeMetaF32Buffer?.destroy();
            this.nodeMetaF32Buffer = this.device.createBuffer({
                label: "TextLayer NodeMetaF32",
                size: f32Bytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.nodeMetaU32Buffer || this.nodeCapacity < capacity) {
            this.nodeMetaU32Buffer?.destroy();
            this.nodeMetaU32Buffer = this.device.createBuffer({
                label: "TextLayer NodeMetaU32",
                size: u32Bytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        this.nodeCapacity = capacity;
    }

    private createOrResizeCharBuffers(capacity: number): void {
        const outBytes = capacity * 12 * 4;
        if (!this.charPackedBuffer || this.gpuCapacity < capacity) {
            this.charPackedBuffer?.destroy();
            this.charPackedBuffer = this.device.createBuffer({
                label: "TextLayer CharPacked",
                size: capacity * 8,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
            this.gpuInstanceBuffer?.destroy();
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: "TextLayer Instance",
                size: outBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX,
            });
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: "TextLayer Counter",
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: "TextLayer IndirectArgs",
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST,
            });
        }
        this.gpuCapacity = capacity;
    }

    private buildComputePipeline(): void {
        const widthWGSL = `
            struct Glyph { data: array<f32>, } // 128*10 floats
            struct NodeF32 { data: array<f32>, } // per node 8 floats (cx,cy,r,g,b,a,totalWidth,pad)
            struct NodeU32 { data: array<u32>, } // per node 2 u32 (offset,len)
            struct CharPacked { data: array<u32>, } // [code, nodeId] pairs
            struct Params { nodeCount: u32, charCount: u32, _p0: u32, _p1: u32 }


            @group(0) @binding(1) var<storage, read> glyph: Glyph;
            @group(0) @binding(2) var<storage, read_write> nodeF32: NodeF32;
            @group(0) @binding(3) var<storage, read> nodeU32: NodeU32;
            @group(0) @binding(5) var<storage, read> packed: CharPacked;
            @group(0) @binding(9) var<storage, read> params: Params;

            const FONT_SIZE: f32 = 14.0;

            @compute @workgroup_size(${this.cullWGSize})
            fn width_pass(@builtin(global_invocation_id) gid: vec3<u32>) {
            let id = gid.x; // node id
            if (id >= params.nodeCount) { return; }
            let baseU = id * 2u;
            let off = nodeU32.data[baseU + 0u];
            let len = nodeU32.data[baseU + 1u];
            var total: f32 = 0.0;
            for (var k: u32 = 0u; k < len; k = k + 1u) {
                let code = packed.data[(off + k) * 2u] & 127u;
                let gbase = code * 10u;
                let adv = glyph.data[gbase + 0u];
                total = total + adv * FONT_SIZE;
            }
                nodeF32.data[id * 8u + 6u] = total;
            }
        `;
        const cullWGSL = `
            struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32>, }
            struct Glyph { data: array<f32>, } // 128*10 floats
            struct NodeF32 { data: array<f32>, } // per node 8 floats (cx,cy,r,g,b,a,totalWidth,pad)
            struct NodeU32 { data: array<u32>, } // per node 2 u32 (offset,len)
            struct CharPacked { data: array<u32>, }
            struct OutChars { data: array<f32>, }    // 12 floats per instance
            struct Counter { value: atomic<u32>, }
            struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32, }
            struct Params { nodeCount: u32, charCount: u32, _p0: u32, _p1: u32 }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;
            @group(0) @binding(1) var<storage, read> glyph: Glyph;
            @group(0) @binding(2) var<storage, read> nodeF32: NodeF32;
            @group(0) @binding(3) var<storage, read> nodeU32: NodeU32;
            @group(0) @binding(5) var<storage, read> packed: CharPacked;
            @group(0) @binding(7) var<storage, read_write> outChars: OutChars;
            @group(0) @binding(8) var<storage, read_write> counter: Counter;
            @group(0) @binding(9) var<storage, read> params: Params;

            const FONT_SIZE: f32 = 14.0;

            fn rectIntersectsScreen(p: vec2<f32>, s: vec2<f32>) -> bool {
                let a = (uniforms.transform * vec3<f32>(p, 1.0)).xy;
                let b = (uniforms.transform * vec3<f32>(p + s, 1.0)).xy;
                let mn = min(a, b);
                let mx = max(a, b);
                let eps = 1.0;
                let screenMin = vec2<f32>(-eps, -eps);
                let screenMax = uniforms.resolution + vec2<f32>(eps, eps);
                let disjoint = (mx.x <= screenMin.x) || (mn.x >= screenMax.x) || (mx.y <= screenMin.y) || (mn.y >= screenMax.y);
                return !disjoint;
            }

            @compute @workgroup_size(${this.cullWGSize})
            fn layout_cull(@builtin(global_invocation_id) gid: vec3<u32>) {
                let j = gid.x; // char id
                if (j >= params.charCount) { return; }
                let nid = packed.data[j * 2u + 1u];
                let baseU = nid * 2u;
                let off = nodeU32.data[baseU + 0u];
                let len = nodeU32.data[baseU + 1u];

                let local = j - off;
                let code = packed.data[j * 2u] & 127u;
                let gbase = code * 10u;
                let adv = glyph.data[gbase + 0u];
                let bearingX = glyph.data[gbase + 1u];
                let bearingY = glyph.data[gbase + 2u];
                let gw = glyph.data[gbase + 3u] * FONT_SIZE;
                let gh = glyph.data[gbase + 4u] * FONT_SIZE;
                let u0 = glyph.data[gbase + 5u];
                let v0 = glyph.data[gbase + 6u];
                let u1 = glyph.data[gbase + 7u];
                let v1 = glyph.data[gbase + 8u];

                var pen: f32 = 0.0;
                for (var k: u32 = 0u; k < local; k = k + 1u) {
                    let codeK = packed.data[(off + k) * 2u] & 127u;
                    let gk = codeK * 10u;
                    pen = pen + glyph.data[gk + 0u] * FONT_SIZE;
                }
                let widthTotal = nodeF32.data[nid * 8u + 6u];
                let cx = nodeF32.data[nid * 8u + 0u];
                let cy = nodeF32.data[nid * 8u + 1u];
                let r = nodeF32.data[nid * 8u + 2u];
                let g = nodeF32.data[nid * 8u + 3u];
                let b = nodeF32.data[nid * 8u + 4u];
                let a = nodeF32.data[nid * 8u + 5u];
                let x = cx - widthTotal * 0.5 + pen + bearingX * FONT_SIZE;
                let y = cy + 0.15 * FONT_SIZE + bearingY * FONT_SIZE;
                let pos = vec2<f32>(x, y);
                let size = vec2<f32>(gw, gh);
                if (!rectIntersectsScreen(pos, size)) { return; }
                let idx = atomicAdd(&counter.value, 1u);
                let o = idx * 12u;
                outChars.data[o + 0u] = pos.x;
                outChars.data[o + 1u] = pos.y;
                outChars.data[o + 2u] = size.x;
                outChars.data[o + 3u] = size.y;
                outChars.data[o + 4u] = u0;
                outChars.data[o + 5u] = v0;
                outChars.data[o + 6u] = u1;
                outChars.data[o + 7u] = v1;
                outChars.data[o + 8u] = r;
                outChars.data[o + 9u] = g;
                outChars.data[o + 10u] = b;
                outChars.data[o + 11u] = a;
            }
        `;
        const finalizeWGSL = `
            struct Counter { value: atomic<u32>, }
            struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32, }
            @group(0) @binding(3) var<storage, read_write> counter: Counter;
            @group(0) @binding(4) var<storage, read_write> args: IndirectArgs;
            @compute @workgroup_size(1)
            fn set_args() {
                let count = atomicLoad(&counter.value);
                args.vertexCount = 6u;
                args.instanceCount = count;
                args.firstVertex = 0u;
                args.firstInstance = 0u;
            }
        `;
        this.widthPipeline = this.device.createComputePipeline({
            label: "TextLayer Width Pipeline",
            layout: "auto",
            compute: { module: this.device.createShaderModule({ code: widthWGSL }), entryPoint: "width_pass" },
        });
        this.cullPipeline = this.device.createComputePipeline({
            label: "TextLayer LayoutCull Pipeline",
            layout: "auto",
            compute: { module: this.device.createShaderModule({ code: cullWGSL }), entryPoint: "layout_cull" },
        });
        this.finalizePipeline = this.device.createComputePipeline({
            label: "TextLayer Finalize Pipeline",
            layout: "auto",
            compute: { module: this.device.createShaderModule({ code: finalizeWGSL }), entryPoint: "set_args" },
        });
    }
}
