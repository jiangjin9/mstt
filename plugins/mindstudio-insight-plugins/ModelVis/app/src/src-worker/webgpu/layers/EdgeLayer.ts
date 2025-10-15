/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Layer } from './Layer';
import { EdgeProgram } from '../programs/EdgeProgram';
import { bezierSegmentsFromPoints } from '../tools/edge';
export class EdgeLayer extends Layer {
    private type = 'edge';
    private uniformBindGroup: GPUBindGroup;
    private edgeDataBuffer?: GPUBuffer;
    private gpuInstanceBuffer?: GPUBuffer;
    private gpuCounterBuffer?: GPUBuffer;
    private gpuArgsBuffer?: GPUBuffer;
    private cullPipeline?: GPUComputePipeline;
    private finalizePipeline?: GPUComputePipeline;
    private cullBindGroup?: GPUBindGroup;
    private finalizeBindGroup?: GPUBindGroup;
    private gpuCapacity: number = 0;
    private cullWGSize: number = 128;
    private edgeWidth: number = 1;
    private edgeColor: string = '#99CCC9';
    private indexCount: number = -1;

    constructor(device: GPUDevice, private edgeProgram: EdgeProgram, private uniformBuffer: GPUBuffer, edgeOption: LayerOption) {
        super(device);
        this.type = edgeOption.type;
        this.edgeWidth = edgeOption.width ?? this.edgeWidth;
        this.edgeColor = edgeOption.color ?? this.edgeColor;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.edgeProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }],
        });
    }

    render(renderPass: GPURenderPassEncoder, options: RenderOptions): void {
        if (options.transform.scale < 0.3) {
            return;
        }
        if (this.gpuInstanceBuffer === undefined || this.gpuArgsBuffer === undefined) {
            return;
        }

        this.edgeProgram.drawIndirect({
            renderPass,
            instanceBuffer: this.gpuInstanceBuffer,
            argsBuffer: this.gpuArgsBuffer,
            uniformBindGroup: this.uniformBindGroup,
        });
    }

    prepareGPUCull(data: RenderData, options: RenderOptions): void {
        const edges = data[this.type] || [];
        const allSegments: Segment[] = [];
        edges.forEach((edge: RenderEdge) => {
            const segments = bezierSegmentsFromPoints(edge.points);
            allSegments.push(...segments, {
                ...segments[segments.length - 1],
                kind: 1,
            });
        })
        const segCount = Math.max(1, allSegments.length);

        if (!this.gpuInstanceBuffer || this.gpuCapacity < segCount) {
            this.createOrResizeGpuBuffers(segCount);
        }
        if (!this.cullPipeline || !this.finalizePipeline) {
            this.buildComputePipelines();
        }

        const c = this.parseColor(this.edgeColor);
        const packed = new Float32Array(segCount * 14);
        allSegments.forEach((item, index) => {
            const { p0, p1, c1, c2, kind } = item;
            const base = index * 14;
            packed[base + 0] = p0.x;
            packed[base + 1] = p0.y;
            packed[base + 2] = p1.x;
            packed[base + 3] = p1.y;
            packed[base + 4] = c[0];
            packed[base + 5] = c[1];
            packed[base + 6] = c[2];
            packed[base + 7] = c[3];
            packed[base + 8] = this.edgeWidth;
            packed[base + 9] = kind;
            packed[base + 10] = c1.x;
            packed[base + 11] = c1.y;
            packed[base + 12] = c2.x;
            packed[base + 13] = c2.y;
        })
        this.indexCount = segCount

        this.device.queue.writeBuffer(this.edgeDataBuffer!, 0, packed);
        const u32 = new Uint32Array([128, 0, this.indexCount >>> 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32);
        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.edgeDataBuffer! } },
                { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } },
            ]
        });
        this.finalizeBindGroup = this.device.createBindGroup({
            layout: this.finalizePipeline!.getBindGroupLayout(0),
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

        const u32 = new Uint32Array([128, 0, this.indexCount >>> 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32);

        const pass = commandEncoder.beginComputePass();
        pass.setPipeline(this.cullPipeline);
        pass.setBindGroup(0, this.cullBindGroup);
        const WG = this.cullWGSize;
        const workgroups = Math.ceil(Math.max(1, this.indexCount) / WG);
        pass.dispatchWorkgroups(workgroups);
        pass.end();
        const finalize = commandEncoder.beginComputePass();
        finalize.setPipeline(this.finalizePipeline);
        finalize.setBindGroup(0, this.finalizeBindGroup!);
        finalize.dispatchWorkgroups(1);
        finalize.end();
    }

    private createOrResizeGpuBuffers(capacity: number): void {
        const sizeBytes = capacity * 14 * 4;
        if (!this.edgeDataBuffer || this.gpuCapacity < capacity) {
            this.edgeDataBuffer?.destroy();
            this.edgeDataBuffer = this.device.createBuffer({
                label: 'EdgeLayer EdgeData',
                size: sizeBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
            this.gpuInstanceBuffer?.destroy();
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: 'EdgeLayer InstanceBuffer',
                size: sizeBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX,
            });
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: 'EdgeLayer Counter',
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: 'EdgeLayer IndirectArgs',
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST,
            });
        }
        this.gpuCapacity = capacity;
    }

    private buildComputePipelines(): void {
        const cullWGSL = `
            struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32>, }
            struct EdgeInBuffer { data: array<f32>, }
            struct InstanceBuffer { data: array<f32>, }
            struct Counter { value: atomic<u32>, }
            struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32, }

            @group(0) @binding(0) var<uniform> uniforms: Uniforms;
            @group(0) @binding(1) var<storage, read> edgesIn: EdgeInBuffer;
            @group(0) @binding(2) var<storage, read_write> instances: InstanceBuffer;
            @group(0) @binding(3) var<storage, read_write> counter: Counter;
            @group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

            fn maxScaleFrom(m: mat3x3<f32>) -> f32 {
                let a = m[0].x; let b = m[0].y;
                let c = m[1].x; let d = m[1].y;
                let scaleX = max(1e-6, length(vec2<f32>(a, b)));
                let scaleY = max(1e-6, length(vec2<f32>(c, d)));
                return max(scaleX, scaleY);
            }

            fn lineIntersectsScreen(p0: vec2<f32>, p1: vec2<f32>, expandPx: f32) -> bool {
                let a = (uniforms.transform * vec3<f32>(p0, 1.0)).xy;
                let b = (uniforms.transform * vec3<f32>(p1, 1.0)).xy;
                let minp = min(a, b);
                let maxp = max(a, b);
                let eps = expandPx + 1.0;
                let screenMin = vec2<f32>(-eps, -eps);
                let screenMax = uniforms.resolution + vec2<f32>(eps, eps);
                let disjoint = (maxp.x <= screenMin.x) || (minp.x >= screenMax.x) || (maxp.y <= screenMin.y) || (minp.y >= screenMax.y);
                return !disjoint;
            }

            @compute @workgroup_size(${this.cullWGSize})
            fn cull(@builtin(global_invocation_id) gid: vec3<u32>) {
                let i = gid.x;
                let N = args.firstVertex; // edge count passed via firstVertex
                if (i >= N) { return; }

                let baseIn = i * 14u;
                let p0 = vec2<f32>(edgesIn.data[baseIn + 0u], edgesIn.data[baseIn + 1u]);
                let p1 = vec2<f32>(edgesIn.data[baseIn + 2u], edgesIn.data[baseIn + 3u]);
                let col = vec4<f32>(edgesIn.data[baseIn + 4u], edgesIn.data[baseIn + 5u], edgesIn.data[baseIn + 6u], edgesIn.data[baseIn + 7u]);
                let widthWorld = edgesIn.data[baseIn + 8u];
                let kind = edgesIn.data[baseIn + 9u];
                let c1 = vec2<f32>(edgesIn.data[baseIn + 10u], edgesIn.data[baseIn + 11u]);
                let c2 = vec2<f32>(edgesIn.data[baseIn + 12u], edgesIn.data[baseIn + 13u]);

                let s = maxScaleFrom(uniforms.transform);
                let widthPx = clamp(widthWorld * s, 0.5, 64.0);

                if (!lineIntersectsScreen(p0, p1, widthPx)) { return; }

                let idx = atomicAdd(&counter.value, 1u);
                let base = idx * 14u;
                instances.data[base + 0u] = p0.x;
                instances.data[base + 1u] = p0.y;
                instances.data[base + 2u] = p1.x;
                instances.data[base + 3u] = p1.y;
                instances.data[base + 4u] = col.x;
                instances.data[base + 5u] = col.y;
                instances.data[base + 6u] = col.z;
                instances.data[base + 7u] = col.w;
                instances.data[base + 8u] = widthPx;
                instances.data[base + 9u] = kind;
                instances.data[base + 10u] = c1.x;
                instances.data[base + 11u] = c1.y;
                instances.data[base + 12u] = c2.x;
                instances.data[base + 13u] = c2.y;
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
                args.vertexCount = 128u;
                args.instanceCount = count;
                args.firstVertex = 0u;
                args.firstInstance = 0u;
            }
        `;
        this.cullPipeline = this.device.createComputePipeline({
            label: 'EdgeLayer Cull Pipeline',
            layout: 'auto',
            compute: { module: this.device.createShaderModule({ code: cullWGSL }), entryPoint: 'cull' },
        });
        this.finalizePipeline = this.device.createComputePipeline({
            label: 'EdgeLayer Finalize Pipeline',
            layout: 'auto',
            compute: { module: this.device.createShaderModule({ code: finalizeWGSL }), entryPoint: 'set_args' },
        });
    }
}
