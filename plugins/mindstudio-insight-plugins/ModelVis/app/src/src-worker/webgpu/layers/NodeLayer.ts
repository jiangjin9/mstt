/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Layer } from "./Layer";
import { NodeProgram } from "../programs/NodeProgram";
import { getColor } from "../tools/node";
export class NodeLayer extends Layer {
    private type = "node";
    private uniformBindGroup: GPUBindGroup;
    private indexCount: number = -1;
    private nodeDataBuffer?: GPUBuffer;
    private gpuInstanceBuffer?: GPUBuffer;
    private gpuCounterBuffer?: GPUBuffer;
    private gpuArgsBuffer?: GPUBuffer;
    private cullPipeline?: GPUComputePipeline;
    private finalizePipeline?: GPUComputePipeline;
    private cullBindGroup?: GPUBindGroup;
    private finalizeBindGroup?: GPUBindGroup;
    private gpuCapacity: number = 0;
    private cullWGSize: number = 128;
    private strokeWidth: number = 2;

    constructor(device: GPUDevice, private nodeProgram: NodeProgram, private uniformBuffer: GPUBuffer, NodeOption: LayerOption) {
        super(device);
        this.type = NodeOption.type;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.nodeProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }],
        });
    }

    prepareGPUCull(data: RenderData, options: RenderOptions): void {
        const nodes = data[this.type] || [];
        if (!this.gpuInstanceBuffer || this.gpuCapacity < nodes.length) {
            this.createOrResizeGpuBuffers(Math.max(nodes.length, 1));
        }
        if (!this.cullPipeline || !this.finalizePipeline) {
            this.buildComputePipelines();
        }

        const packed = new Float32Array(nodes.length * 16);
        nodes.forEach((node: RenderNode, index: number) => {
            let { x, y, width, height, opType, completed, dynamic } = node;
            let fillColor = [0, 0, 0, 0];
            let strokeColor = this.parseColor(getColor(opType, options.theme));
            let isDynamicNode = 0;

            if (this.type === "highlightNode") {
                fillColor = this.parseColor(options.theme === "light" ? "#9F52E0" : "#555555", 0.5);
                strokeColor = this.parseColor(options.theme === "light" ? "#F12C5F" : "#777777", 0.5);
            } else if (opType === "subgraph") {
                fillColor = completed ? [0, 255, 0, 0.5] : [255, 0, 0, 0.5];
                strokeColor = this.parseColor("#00E5FF");
            } else if (data.showDynamicNodes && (dynamic || opType === "Concat")) {
                fillColor = this.parseColor("#1E9CEF");
                isDynamicNode = 1;
            }
            const base = index * 16;
            packed[base + 0] = x;
            packed[base + 1] = y;
            packed[base + 2] = width;
            packed[base + 3] = height;
            packed[base + 4] = fillColor[0];
            packed[base + 5] = fillColor[1];
            packed[base + 6] = fillColor[2];
            packed[base + 7] = fillColor[3];
            packed[base + 8] = strokeColor[0];
            packed[base + 9] = strokeColor[1];
            packed[base + 10] = strokeColor[2];
            packed[base + 11] = strokeColor[3];
            packed[base + 12] = this.strokeWidth;
            packed[base + 13] = isDynamicNode;
            packed[base + 14] = 0;
            packed[base + 15] = 0;
        });

        this.device.queue.writeBuffer(this.nodeDataBuffer!, 0, packed);
        this.indexCount = nodes.length;
        const u32 = new Uint32Array([6, 0, this.indexCount >>> 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32);
        const cullLayout = this.cullPipeline!.getBindGroupLayout(0);
        this.cullBindGroup = this.device.createBindGroup({
            layout: cullLayout,
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.nodeDataBuffer! } },
                { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } },
            ]
        });
        const finalizeLayout = this.finalizePipeline!.getBindGroupLayout(0);
        this.finalizeBindGroup = this.device.createBindGroup({
            layout: finalizeLayout,
            entries: [
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } },
            ]
        });
    }

    executeGPUCull(commandEncoder: GPUCommandEncoder): void {
        if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline) {
            return;
        }

        const u32 = new Uint32Array([6, 0, this.indexCount >>> 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32);

        const pass = commandEncoder.beginComputePass();
        pass.setPipeline(this.cullPipeline);
        pass.setBindGroup(0, this.cullBindGroup);
        const workgroups = Math.ceil(Math.max(1, this.indexCount) / this.cullWGSize);
        pass.dispatchWorkgroups(workgroups);
        pass.end();
        const finalize = commandEncoder.beginComputePass();
        finalize.setPipeline(this.finalizePipeline);
        finalize.setBindGroup(0, this.finalizeBindGroup!);
        finalize.dispatchWorkgroups(1);
        finalize.end();
    }

    render(renderPass: GPURenderPassEncoder, options: RenderOptions): void {
        if (this.gpuInstanceBuffer === undefined || this.gpuArgsBuffer === undefined) {
            return;
        }

        this.nodeProgram.drawIndirect({
            renderPass,
            instanceBuffer: this.gpuInstanceBuffer,
            argsBuffer: this.gpuArgsBuffer,
            uniformBindGroup: this.uniformBindGroup,
        });
    }

    private createOrResizeGpuBuffers(capacityNodes: number): void {
        const nodeBytes = capacityNodes * 16 * 4;
        if (!this.nodeDataBuffer || this.gpuCapacity < capacityNodes) {
            this.nodeDataBuffer?.destroy();
            this.nodeDataBuffer = this.device.createBuffer({
                label: "NodeLayer NodeDataBuffer",
                size: nodeBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        const instanceBytes = capacityNodes * 2 * 12 * 4;
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacityNodes) {
            this.gpuInstanceBuffer?.destroy();
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: "NodeLayer InstanceBuffer",
                size: instanceBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX,
            });
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: "NodeLayer CounterBuffer",
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: "NodeLayer IndirectArgs",
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST,
            });
        }
        this.gpuCapacity = capacityNodes;
    }

    private buildComputePipelines(): void {
        const cullWGSL = `
            struct Uniforms {
                transform: mat3x3<f32>,
                resolution: vec2<f32>,
            }
            struct NodeIn {
                pos: vec2<f32>,
                size: vec2<f32>,
                fillColor: vec4<f32>,
                strokeColor: vec4<f32>,
                strokeWidth: f32,
                isDynamic: f32,
            }
            struct NodeInBuffer { data: array<NodeIn>, }
            struct InstanceBuffer { data: array<f32>, }
            struct Counter { value: atomic<u32>, }
            struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32, }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;
            @group(0) @binding(1) var<storage, read> nodesIn: NodeInBuffer;
            @group(0) @binding(2) var<storage, read_write> instances: InstanceBuffer;
            @group(0) @binding(3) var<storage, read_write> counter: Counter;
            @group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

            fn rectIntersectsScreen(pos: vec2<f32>, size: vec2<f32>, _margin: f32) -> bool {
                let p0 = (uniforms.transform * vec3<f32>(pos, 1.0)).xy;
                let p1 = (uniforms.transform * vec3<f32>(pos + size, 1.0)).xy;
                let minp = min(p0, p1);
                let maxp = max(p0, p1);
                let eps = 1.0; // small hysteresis to avoid flicker on boundary
                let screenMin = vec2<f32>(-eps, -eps);
                let screenMax = uniforms.resolution + vec2<f32>(eps, eps);

                let disjoint = (maxp.x <= screenMin.x) || (minp.x >= screenMax.x) || (maxp.y <= screenMin.y) || (minp.y >= screenMax.y);
                return !disjoint;
            }

            fn maxScaleFrom(m: mat3x3<f32>) -> f32 {
                let a = m[0].x; let b = m[0].y;
                let c = m[1].x; let d = m[1].y;
                let scaleX = max(1e-6, length(vec2<f32>(a, b)));
                let scaleY = max(1e-6, length(vec2<f32>(c, d)));
                return max(scaleX, scaleY);
            }

            fn rectIntersectsWithStroke(pos: vec2<f32>, size: vec2<f32>, strokeWidthPx: f32) -> bool {

                let s = maxScaleFrom(uniforms.transform);
                let expand = strokeWidthPx / s;
                let posE = pos - vec2<f32>(expand, expand);
                let sizeE = size + vec2<f32>(2.0 * expand, 2.0 * expand);
                return rectIntersectsScreen(posE, sizeE, 0.0);
            }

            @compute @workgroup_size(${this.cullWGSize})
            fn cull(@builtin(global_invocation_id) gid: vec3<u32>) {
                let i = gid.x;

                let N = args.firstVertex;
                if (i >= N) { return; }
                let n = nodesIn.data[i];

                let visibleFill = rectIntersectsScreen(n.pos, n.size, 0.0);
                let visibleStroke = rectIntersectsWithStroke(n.pos, n.size, n.strokeWidth);
                if (!(visibleFill || visibleStroke)) { return; }

                let base = f32(i) / max(1.0, f32(N));
                let zFill = clamp(base + 1e-4, 0.0, 1.0);
                let zStroke = clamp(base - 1e-4, 0.0, 1.0);

                let idxFill = atomicAdd(&counter.value, 1u);
                let baseF = idxFill * 12u;
                instances.data[baseF + 0u] = n.pos.x;
                instances.data[baseF + 1u] = n.pos.y;
                instances.data[baseF + 2u] = n.size.x;
                instances.data[baseF + 3u] = n.size.y;
                instances.data[baseF + 4u] = n.fillColor.x;
                instances.data[baseF + 5u] = n.fillColor.y;
                instances.data[baseF + 6u] = n.fillColor.z;
                instances.data[baseF + 7u] = n.fillColor.w;
                instances.data[baseF + 8u] = 0.0;   // strokeWidth，填充时无效
                instances.data[baseF + 9u] = n.isDynamic;
                instances.data[baseF + 10u] = 0.0;  // mode fill
                instances.data[baseF + 11u] = zFill;

                let idxStroke = atomicAdd(&counter.value, 1u);
                let baseS = idxStroke * 12u;
                instances.data[baseS + 0u] = n.pos.x;
                instances.data[baseS + 1u] = n.pos.y;
                instances.data[baseS + 2u] = n.size.x;
                instances.data[baseS + 3u] = n.size.y;
                instances.data[baseS + 4u] = n.strokeColor.x;
                instances.data[baseS + 5u] = n.strokeColor.y;
                instances.data[baseS + 6u] = n.strokeColor.z;
                instances.data[baseS + 7u] = n.strokeColor.w;
                instances.data[baseS + 8u] = n.strokeWidth;
                instances.data[baseS + 9u] = n.isDynamic;
                instances.data[baseS + 10u] = 1.0;  // mode stroke
                instances.data[baseS + 11u] = zStroke;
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
                args.firstVertex = 0u; // reset N field back to 0 for subsequent drawIndirect
                args.firstInstance = 0u;
            }
        `;
        this.cullPipeline = this.device.createComputePipeline({
            label: "NodeLayer Cull Pipeline",
            layout: "auto",
            compute: {
                module: this.device.createShaderModule({ code: cullWGSL }),
                entryPoint: "cull",
            },
        });
        this.finalizePipeline = this.device.createComputePipeline({
            label: "NodeLayer Finalize Pipeline",
            layout: "auto",
            compute: {
                module: this.device.createShaderModule({ code: finalizeWGSL }),
                entryPoint: "set_args",
            },
        });
    }
}
