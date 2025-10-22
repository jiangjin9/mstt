import { bezierSegmentsFromPoints } from "hardware/src/shared/edge-processing"
import { hexToRgba, processEdgesWithHighlight } from "../../shared"
import type { LayerData, LayerStyle, PaintContext } from "../../shared"
import type { PolygonProgram } from "../programs"
import shaders from "../shaders"
import { Layer } from "./Layer"

export class PolygonLayer extends Layer {
    private type: string
    uniformBindGroup: GPUBindGroup
    polygonDataBuffer?: GPUBuffer
    gpuInstanceBuffer?: GPUBuffer
    gpuCounterBuffer?: GPUBuffer
    gpuArgsBuffer?: GPUBuffer
    cullPipeline?: GPUComputePipeline
    finalizePipeline?: GPUComputePipeline
    cullBindGroup?: GPUBindGroup
    finalizeBindGroup?: GPUBindGroup
    gpuCapacity = 0
    cullWGSize = 128
    indexCount = -1
    private edgeWidthDefult: number = 1;
    private edgeColorDefult: string = '#000000';
    private isDashedDefult: boolean = false;

    constructor(
        device: GPUDevice,
        private polygonProgram: PolygonProgram,
        private uniformBuffer: GPUBuffer,
        polygonOption: PolygonOption
    ) {
        super(device)
        this.type = polygonOption.type;

        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.polygonProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
        })
    }

    render(renderPass: GPURenderPassEncoder, data: LayerData, options: PaintContext) {
        if (this.gpuInstanceBuffer && this.gpuArgsBuffer) {
            this.polygonProgram.drawIndirect({
                renderPass,
                instanceBuffer: this.gpuInstanceBuffer,
                argsBuffer: this.gpuArgsBuffer,
                uniformBindGroup: this.uniformBindGroup
            })
        }
        return
    }

    // 将边分成直线段
    private bezierSegmentsFromPoints(points: Point[]): Array<{ p0: Point; p1: Point }> {
        const segments: Array<{ p0: Point; p1: Point }> = [];
        if (points.length < 2) return segments;
        for (let i = 0; i < points.length - 1; i++) {
            const p0 = points[i];
            const p1 = points[i + 1];
            segments.push({ p0, p1 });
        }
        segments.push({ p0: points[points.length - 1], p1: points[0] });
        return segments;
    }

    prepareGPUCull(data: LayerData, style: LayerStyle, options: PaintContext) {
        const polygons = data[this.type] ?? [];

        const allSegments: Array<{ p0: Point; p1: Point }> = [];
        polygons.forEach((polygon: { points: Point[] }) => {
            const segments = this.bezierSegmentsFromPoints(polygon.points);
            allSegments.push(...segments);
        })

        this.indexCount = Math.max(1, allSegments.length)
        if (!this.gpuInstanceBuffer || this.gpuCapacity < this.indexCount)
            this.createOrResizeGpuBuffers(this.indexCount)
        if (!this.cullPipeline || !this.finalizePipeline) this.buildComputePipelines()

        const edgeLightColor = style.paint["edge-color-light"] ?? style.paint["edge-color"] ?? this.edgeColorDefult
        const edgeDarkColor = style.paint["edge-color-dark"] ?? style.paint["edge-color"] ?? this.edgeColorDefult
        const color = options.theme === "light" ? edgeLightColor : edgeDarkColor;
        const c = hexToRgba(color)
        const edgeWidth = style.paint["edge-width"] ?? this.edgeWidthDefult
        const isDashed = style.paint["is-dashed"] ?? this.isDashedDefult

        const packed = new Float32Array(this.indexCount * 10)
        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i]
            const o = i * 10
            packed[o + 0] = curve.p0.x
            packed[o + 1] = curve.p0.y
            packed[o + 2] = curve.p1.x
            packed[o + 3] = curve.p1.y
            packed[o + 4] = c[0]
            packed[o + 5] = c[1]
            packed[o + 6] = c[2]
            packed[o + 7] = c[3]
            packed[o + 8] = edgeWidth
            packed[o + 9] = isDashed ? 1 : 0
        }

        this.device.queue.writeBuffer(this.polygonDataBuffer!, 0, packed)
        // const u32 = new Uint32Array(4)
        // u32[0] = 128
        // u32[1] = 0
        // u32[2] = this.indexCount >>> 0
        // u32[3] = 0
        // this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2))
        // this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32)
        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.polygonDataBuffer! } },
                { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
            ]
        })
        this.finalizeBindGroup = this.device.createBindGroup({
            layout: this.finalizePipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
                { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
            ]
        })
    }

    executeGPUCull(commandEncoder: GPUCommandEncoder) {
        if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline) return
        const u32 = new Uint32Array(4)
        u32[0] = 128
        u32[1] = 0
        u32[2] = this.indexCount >>> 0
        u32[3] = 0
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2))
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32)
        const pass = commandEncoder.beginComputePass()
        pass.setPipeline(this.cullPipeline)
        pass.setBindGroup(0, this.cullBindGroup)
        const WG = this.cullWGSize
        const workgroups = Math.ceil(Math.max(1, this.gpuCapacity) / WG)
        pass.dispatchWorkgroups(workgroups)
        pass.end()
        const finalize = commandEncoder.beginComputePass()
        finalize.setPipeline(this.finalizePipeline)
        finalize.setBindGroup(0, this.finalizeBindGroup!)
        finalize.dispatchWorkgroups(1)
        finalize.end()
    }

    private createOrResizeGpuBuffers(capacity: number) {
        const inBytes = capacity * 10 * 4
        if (!this.polygonDataBuffer || this.gpuCapacity < capacity) {
            this.polygonDataBuffer?.destroy()
            this.polygonDataBuffer = this.device.createBuffer({
                label: "PolygonLayer PolygonData",
                size: inBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            })
        }
        const instanceBytes = capacity * 10 * 4
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
            this.gpuInstanceBuffer?.destroy()
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: "PolygonLayer InstanceBuffer",
                size: instanceBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
            })
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: "PolygonLayer Counter",
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            })
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: "PolygonLayer IndirectArgs",
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
            })
        }
        this.gpuCapacity = capacity
    }

    private buildComputePipelines() {
        const cullWGSL = shaders.polygonCull.replace("WORKGROUP_SIZE", this.cullWGSize.toString())
        const finalizeWGSL = shaders.polygonFinalize

        this.cullPipeline = this.device.createComputePipeline({
            label: "PolygonLayer Cull Pipeline",
            layout: "auto",
            compute: {
                module: this.device.createShaderModule({ code: cullWGSL }),
                entryPoint: "cull"
            }
        })
        this.finalizePipeline = this.device.createComputePipeline({
            label: "PolygonLayer Finalize Pipeline",
            layout: "auto",
            compute: {
                module: this.device.createShaderModule({ code: finalizeWGSL }),
                entryPoint: "set_args"
            }
        })
    }

}
