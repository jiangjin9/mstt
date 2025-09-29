import { Layer } from "./Layer";
import { NodeProgram } from "../programs/NodeProgram";
export class NodeLayer extends Layer {
    readonly type = "node";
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
    constructor(device: GPUDevice, private nodeProgram: NodeProgram, private uniformBuffer: GPUBuffer) {
        super(device);
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.nodeProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
        });
    }
    prepareGPUCull(data: NodesEdges, style: LayerStyle, options: RenderOptions) {
        const nodes = data.nodes || [];
        if (nodes.length === 0)
            return;
        if (!this.gpuInstanceBuffer || this.gpuCapacity < nodes.length) {
            this.createOrResizeGpuBuffers(Math.max(nodes.length, 1));
        }
        if (!this.cullPipeline || !this.finalizePipeline) {
            this.buildComputePipelines();
        }
        if (!this.nodeDataBuffer || this.indexCount !== nodes.length) {
            const paint = style.paint || ({} as any);
            const strokeColorDefault: string = (paint["node-stroke-color"] as string) ?? "#333333";
            const strokeWidthDefault: number = (paint["node-stroke-width"] as number) ?? 2;
            const colorDefault: string = (paint["node-color"] as string) ?? "#4CAF50";
            const packed = new Float32Array(nodes.length * 16);
            for (let i = 0; i < nodes.length; i++) {
                const n = nodes[i];
                const o = i * 16;
                packed[o + 0] = n.x;
                packed[o + 1] = n.y;
                packed[o + 2] = n.width;
                packed[o + 3] = n.height;
                const fill = this.parseColor(colorDefault);
                packed[o + 4] = fill[0];
                packed[o + 5] = fill[1];
                packed[o + 6] = fill[2];
                packed[o + 7] = fill[3];
                const sc = this.parseColor(strokeColorDefault);
                packed[o + 8] = sc[0];
                packed[o + 9] = sc[1];
                packed[o + 10] = sc[2];
                packed[o + 11] = sc[3];
                packed[o + 12] = strokeWidthDefault;
                packed[o + 13] = 0;
                packed[o + 14] = 0;
                packed[o + 15] = 0;
            }
            this.device.queue.writeBuffer(this.nodeDataBuffer!, 0, packed);
            this.indexCount = nodes.length;
        }
        const zero = new Uint32Array([0, 0, 0, 0]);
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero.subarray(0, 1));
        zero[0] = 6;
        zero[1] = 0;
        zero[2] = Math.max(0, this.indexCount >>> 0);
        zero[3] = 0;
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, zero);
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
    executeGPUCull(commandEncoder: GPUCommandEncoder) {
        if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline)
            return;

        const zero = new Uint32Array([0, 0, 0, 0]);
        zero[0] = 6;
        zero[1] = 0;
        zero[2] = Math.max(0, this.indexCount >>> 0);
        zero[3] = 0;
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero.subarray(1, 2));
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, zero);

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
    render(renderPass: GPURenderPassEncoder, data: NodesEdges, options: RenderOptions, style: LayerStyle) {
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
    private createOrResizeGpuBuffers(capacityNodes: number) {
        const nodeBytes = capacityNodes * 16 * 4;
        if (!this.nodeDataBuffer || this.gpuCapacity < capacityNodes) {
            this.nodeDataBuffer?.destroy();
            this.nodeDataBuffer = this.device.createBuffer({
                label: "NodeLayer NodeDataBuffer",
                size: nodeBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
            });
        }
        const instanceBytes = capacityNodes * 2 * 13 * 4;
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
    private buildComputePipelines() {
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
                dash: f32,
                gap: f32,
                _pad: f32,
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
                let baseF = idxFill * 13u;
                instances.data[baseF + 0u] = n.pos.x;
                instances.data[baseF + 1u] = n.pos.y;
                instances.data[baseF + 2u] = n.size.x;
                instances.data[baseF + 3u] = n.size.y;
                instances.data[baseF + 4u] = n.fillColor.x;
                instances.data[baseF + 5u] = n.fillColor.y;
                instances.data[baseF + 6u] = n.fillColor.z;
                instances.data[baseF + 7u] = n.fillColor.w;
                instances.data[baseF + 8u] = 0.0;   // strokeWidth
                instances.data[baseF + 9u] = 0.0;   // dash
                instances.data[baseF + 10u] = 0.0;  // gap
                instances.data[baseF + 11u] = 0.0;  // mode fill
                instances.data[baseF + 12u] = zFill;

                let idxStroke = atomicAdd(&counter.value, 1u);
                let baseS = idxStroke * 13u;
                instances.data[baseS + 0u] = n.pos.x;
                instances.data[baseS + 1u] = n.pos.y;
                instances.data[baseS + 2u] = n.size.x;
                instances.data[baseS + 3u] = n.size.y;
                instances.data[baseS + 4u] = n.strokeColor.x;
                instances.data[baseS + 5u] = n.strokeColor.y;
                instances.data[baseS + 6u] = n.strokeColor.z;
                instances.data[baseS + 7u] = n.strokeColor.w;
                instances.data[baseS + 8u] = n.strokeWidth;
                instances.data[baseS + 9u] = n.dash;
                instances.data[baseS + 10u] = n.gap;
                instances.data[baseS + 11u] = 1.0;  // mode stroke
                instances.data[baseS + 12u] = zStroke;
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
