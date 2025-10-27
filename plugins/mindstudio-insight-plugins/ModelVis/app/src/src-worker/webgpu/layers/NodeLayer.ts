
import type { SpatialIndex } from 'src-worker/tools/spatial'
import type { NodeProgram } from '../programs'
import shaders from '../shaders'
import { Layer } from './Layer'
import { getColor, hexToRgba } from 'src-worker/tools/color'

export class NodeLayer extends Layer {
    readonly type: string = 'nodes'
    private strokeWidthDefault: number = 1
    private gpuCapacity: number = 0
    private cullWGSize: number = 128
    private indexCount: number = 0
    private nodeProgram: NodeProgram
    private uniformBuffer: GPUBuffer
    private uniformBindGroup: GPUBindGroup
    private nodeDataBuffer?: GPUBuffer
    private gpuInstanceBuffer?: GPUBuffer
    private gpuCounterBuffer?: GPUBuffer
    private gpuArgsBuffer?: GPUBuffer
    private cullPipeline?: GPUComputePipeline
    private finalizePipeline?: GPUComputePipeline
    private cullBindGroup?: GPUBindGroup
    private finalizeBindGroup?: GPUBindGroup
    private spatialIndex: SpatialIndex<RenderNode> | null = null
    private cachedNodes: RenderNode[] = []

    constructor(device: GPUDevice, nodeProgram: NodeProgram, uniformBuffer: GPUBuffer, nodeOption: PolygonOption) {
        super(device)
        this.nodeProgram = nodeProgram
        this.uniformBuffer = uniformBuffer
        this.type = nodeOption.type;
        this.uniformBindGroup = this.device.createBindGroup({
            layout: this.nodeProgram.uniformBindGroupLayout,
            entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
        })
    }

    updateSpatialIndex(nodes: RenderNode[]) {
        if (!this.spatialIndex) return
        if (this.cachedNodes !== nodes) {
            this.cachedNodes = nodes
            this.spatialIndex.build(nodes)
        }
    }

    prepareGPUCull(data: RenderData, style: LayerStyle, options: RenderOptions) {
        const nodes = data[this.type] ?? []
        const totalCapacity = nodes.length

        if (!this.gpuInstanceBuffer || this.gpuCapacity < totalCapacity)
            this.createOrResizeGpuBuffers(Math.max(totalCapacity, 1))
        if (!this.cullPipeline || !this.finalizePipeline) this.buildComputePipelines()

        const packed = new Float32Array(totalCapacity * 16)
        const strokeWidth = style.paint['node-stroke-width'] ?? this.strokeWidthDefault

        for (let i = 0; i < nodes.length; i++) {
            const node = nodes[i]
            let { x, y, width, height, opType, completed, dynamic } = node;
            let fillColor = [0, 0, 0, 0];
            let strokeColor = hexToRgba(getColor(opType, options.theme));
            let isDynamicNode = 0;

            if (this.type === 'highlightNodes') {
                fillColor = hexToRgba(options.theme === 'light' ? '#9F52E0' : '#555555', 0.5);
                strokeColor = hexToRgba(options.theme === 'light' ? '#F12C5F' : '#777777', 0.5);
            } else if (opType === 'subgraph') {
                fillColor = hexToRgba(completed ? '#009900' : '#990000', 0.5);
                strokeColor = hexToRgba('#00E5FF');
            } else if (data.markDynamic && (dynamic || opType === 'Concat')) {
                fillColor = hexToRgba('#1E9CEF');
                isDynamicNode = 1;
            }

            const o = i * 16
            packed[o + 0] = x
            packed[o + 1] = y
            packed[o + 2] = width
            packed[o + 3] = height
            packed[o + 4] = fillColor[0]
            packed[o + 5] = fillColor[1]
            packed[o + 6] = fillColor[2]
            packed[o + 7] = fillColor[3]
            packed[o + 8] = strokeColor[0]
            packed[o + 9] = strokeColor[1]
            packed[o + 10] = strokeColor[2]
            packed[o + 11] = strokeColor[3]
            packed[o + 12] = strokeWidth
            packed[o + 13] = isDynamicNode
            packed[o + 14] = 0
            packed[o + 15] = 0
        }

        this.device.queue.writeBuffer(this.nodeDataBuffer!, 0, packed)
        this.indexCount = totalCapacity

        this.cullBindGroup = this.device.createBindGroup({
            layout: this.cullPipeline!.getBindGroupLayout(0),
            entries: [
                { binding: 0, resource: { buffer: this.uniformBuffer } },
                { binding: 1, resource: { buffer: this.nodeDataBuffer! } },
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
        const zero = new Uint32Array([0, 0, 0, 0])
        this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero.subarray(0, 1))
        zero[0] = 6
        zero[1] = 0
        zero[2] = Math.max(0, this.indexCount >>> 0)
        zero[3] = 0
        this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, zero)
        const pass = commandEncoder.beginComputePass()
        pass.setPipeline(this.cullPipeline)
        pass.setBindGroup(0, this.cullBindGroup)
        const WG = this.cullWGSize
        const workgroups = Math.ceil(Math.max(1, this.indexCount) / WG)
        pass.dispatchWorkgroups(workgroups)
        pass.end()
        const finalize = commandEncoder.beginComputePass()
        finalize.setPipeline(this.finalizePipeline)
        finalize.setBindGroup(0, this.finalizeBindGroup!)
        finalize.dispatchWorkgroups(1)
        finalize.end()
    }

    render(renderPass: GPURenderPassEncoder, data: RenderData, options: RenderOptions) {
        if (this.gpuInstanceBuffer && this.gpuArgsBuffer) {
            this.nodeProgram.drawIndirect({
                renderPass,
                instanceBuffer: this.gpuInstanceBuffer,
                argsBuffer: this.gpuArgsBuffer,
                uniformBindGroup: this.uniformBindGroup
            })
            return
        }
    }

    createOrResizeGpuBuffers(capacityNodes: number) {
        const nodeBytes = capacityNodes * 16 * 4
        if (!this.nodeDataBuffer || this.gpuCapacity < capacityNodes) {
            this.nodeDataBuffer?.destroy()
            this.nodeDataBuffer = this.device.createBuffer({
                label: 'NodeLayer NodeDataBuffer',
                size: nodeBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            })
        }
        const instanceBytes = capacityNodes * 2 * 12 * 4
        if (!this.gpuInstanceBuffer || this.gpuCapacity < capacityNodes) {
            this.gpuInstanceBuffer?.destroy()
            this.gpuInstanceBuffer = this.device.createBuffer({
                label: 'NodeLayer InstanceBuffer',
                size: instanceBytes,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
            })
        }
        if (!this.gpuCounterBuffer) {
            this.gpuCounterBuffer = this.device.createBuffer({
                label: 'NodeLayer CounterBuffer',
                size: 4,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
            })
        }
        if (!this.gpuArgsBuffer) {
            this.gpuArgsBuffer = this.device.createBuffer({
                label: 'NodeLayer IndirectArgs',
                size: 16,
                usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
            })
        }
        this.gpuCapacity = capacityNodes
    }

    buildComputePipelines() {
        const cullWGSL = shaders.nodeCull.replace('WORKGROUP_SIZE', this.cullWGSize.toString())
        const finalizeWGSL = shaders.nodeFinalize

        this.cullPipeline = this.device.createComputePipeline({
            label: 'NodeLayer Cull Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: cullWGSL }),
                entryPoint: 'cull'
            }
        })
        this.finalizePipeline = this.device.createComputePipeline({
            label: 'NodeLayer Finalize Pipeline',
            layout: 'auto',
            compute: {
                module: this.device.createShaderModule({ code: finalizeWGSL }),
                entryPoint: 'set_args'
            }
        })
    }
}
