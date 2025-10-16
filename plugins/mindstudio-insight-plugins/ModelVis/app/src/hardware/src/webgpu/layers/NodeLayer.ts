import { Quadtree, RTree, UniformGrid, hexToRgba } from "shared"
import type { SpatialIndex, SpatialIndexType } from "shared"
import type { LayerData, LayerStyle, Node, PaintContext } from "shared"
import type { NodeProgram } from "../programs"
import shaders from "../shaders"
import { Layer } from "./Layer"

export class NodeLayer extends Layer {
  readonly type = "node"

  nodeProgram: NodeProgram
  uniformBuffer: GPUBuffer
  uniformBindGroup: GPUBindGroup
  indexCount = -1
  nodeDataBuffer?: GPUBuffer
  gpuInstanceBuffer?: GPUBuffer
  gpuCounterBuffer?: GPUBuffer
  gpuArgsBuffer?: GPUBuffer
  cullPipeline?: GPUComputePipeline
  finalizePipeline?: GPUComputePipeline
  cullBindGroup?: GPUBindGroup
  finalizeBindGroup?: GPUBindGroup
  gpuCapacity = 0
  cullWGSize = 128
  spatialIndex: SpatialIndex<Node> | null = null
  spatialIndexType: SpatialIndexType
  cachedNodes: Node[] = []
  private lastStateHash = ""

  constructor(
    device: GPUDevice,
    nodeProgram: NodeProgram,
    uniformBuffer: GPUBuffer,
    spatialIndexType: SpatialIndexType = "uniform-grid"
  ) {
    super(device)
    this.nodeProgram = nodeProgram
    this.uniformBuffer = uniformBuffer
    this.spatialIndexType = spatialIndexType
    this.createSpatialIndex()
    this.uniformBindGroup = this.device.createBindGroup({
      layout: this.nodeProgram.uniformBindGroupLayout,
      entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
    })
  }

  createSpatialIndex() {
    switch (this.spatialIndexType) {
      case "uniform-grid":
        this.spatialIndex = new UniformGrid<Node>()
        break
      case "quadtree":
        this.spatialIndex = new Quadtree<Node>()
        break
      case "rtree":
        this.spatialIndex = new RTree<Node>()
        break
      case "none":
        this.spatialIndex = null
        break
    }
  }

  updateSpatialIndex(nodes: Node[]) {
    if (!this.spatialIndex) return
    if (this.cachedNodes !== nodes) {
      this.cachedNodes = nodes
      this.spatialIndex.build(nodes)
    }
  }

  prepareGPUCull(data: LayerData, style: LayerStyle, options: PaintContext) {
    const nodes = data.nodes ?? []
    this.updateSpatialIndex(nodes)

    const totalCapacity = nodes.length

    if (!this.gpuInstanceBuffer || this.gpuCapacity < totalCapacity)
      this.createOrResizeGpuBuffers(Math.max(totalCapacity, 1))
    if (!this.cullPipeline || !this.finalizePipeline) this.buildComputePipelines()

    const stateHash = nodes.map(n => `${n.id}:${n.selected}:${n.hovered}`).join(",")
    const stateChanged = stateHash !== this.lastStateHash

    if (!this.nodeDataBuffer || this.indexCount !== totalCapacity || stateChanged) {
      this.lastStateHash = stateHash
      const paint = style.paint
      const strokeColorDefault = paint["node-stroke-color"]
      const strokeWidthDefault = paint["node-stroke-width"]
      const colorDefault = paint["node-color"]
      const cornerRadiusDefault = paint["node-corner-radius"]

      const packed = new Float32Array(totalCapacity * 16)
      let writeIdx = 0

      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i]

        let strokeColor = n.strokeColor ?? strokeColorDefault
        let strokeWidth = n.strokeWidth ?? strokeWidthDefault
        let strokeDash0 = n.strokeDashArray?.[0] ?? 0
        let strokeDash1 = n.strokeDashArray?.[1] ?? 0

        if (n.selected && options.highlightStyle) {
          strokeColor = options.highlightStyle.strokeColor
          strokeWidth = options.highlightStyle.strokeWidth
          strokeDash0 = options.highlightStyle.strokeDashArray[0]
          strokeDash1 = options.highlightStyle.strokeDashArray[1]
        } else if (n.hovered && options.highlightStyle) {
          strokeColor = options.highlightStyle.hoverColor
          strokeWidth = options.highlightStyle.strokeWidth
          strokeDash0 = options.highlightStyle.strokeDashArray[0]
          strokeDash1 = options.highlightStyle.strokeDashArray[1]
        }

        const o = writeIdx * 16
        packed[o + 0] = n.x
        packed[o + 1] = n.y
        packed[o + 2] = n.width
        packed[o + 3] = n.height
        const fill = hexToRgba(n.color ?? colorDefault)
        packed[o + 4] = fill[0]
        packed[o + 5] = fill[1]
        packed[o + 6] = fill[2]
        packed[o + 7] = fill[3]
        const sc = hexToRgba(strokeColor)
        packed[o + 8] = sc[0]
        packed[o + 9] = sc[1]
        packed[o + 10] = sc[2]
        packed[o + 11] = sc[3]
        packed[o + 12] = strokeWidth
        packed[o + 13] = strokeDash0
        packed[o + 14] = strokeDash1
        packed[o + 15] = n.cornerRadius ?? cornerRadiusDefault
        writeIdx++
      }

      this.device.queue.writeBuffer(this.nodeDataBuffer!, 0, packed)
      this.indexCount = totalCapacity
    }
    const zero = new Uint32Array([0, 0, 0, 0])
    this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, zero.subarray(0, 1))
    zero[0] = 6
    zero[1] = 0
    zero[2] = Math.max(0, this.indexCount >>> 0)
    zero[3] = 0
    this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, zero)
    const cullLayout = this.cullPipeline?.getBindGroupLayout(0)
    this.cullBindGroup = this.device.createBindGroup({
      layout: cullLayout,
      entries: [
        { binding: 0, resource: { buffer: this.uniformBuffer } },
        { binding: 1, resource: { buffer: this.nodeDataBuffer! } },
        { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
        { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
        { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
      ]
    })
    const finalizeLayout = this.finalizePipeline?.getBindGroupLayout(0)
    this.finalizeBindGroup = this.device.createBindGroup({
      layout: finalizeLayout,
      entries: [
        { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
        { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
      ]
    })
  }

  executeGPUCull(commandEncoder: GPUCommandEncoder) {
    if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline) return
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

  render(renderPass: GPURenderPassEncoder, data: LayerData, options: PaintContext) {
    if (!data.nodes || data.nodes.length === 0) return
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
        label: "NodeLayer NodeDataBuffer",
        size: nodeBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    const instanceBytes = capacityNodes * 2 * 14 * 4
    if (!this.gpuInstanceBuffer || this.gpuCapacity < capacityNodes) {
      this.gpuInstanceBuffer?.destroy()
      this.gpuInstanceBuffer = this.device.createBuffer({
        label: "NodeLayer InstanceBuffer",
        size: instanceBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
      })
    }
    if (!this.gpuCounterBuffer) {
      this.gpuCounterBuffer = this.device.createBuffer({
        label: "NodeLayer CounterBuffer",
        size: 4,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    if (!this.gpuArgsBuffer) {
      this.gpuArgsBuffer = this.device.createBuffer({
        label: "NodeLayer IndirectArgs",
        size: 16,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
      })
    }
    this.gpuCapacity = capacityNodes
  }

  buildComputePipelines() {
    const cullWGSL = shaders.nodeCull.replace("WORKGROUP_SIZE", this.cullWGSize.toString())
    const finalizeWGSL = shaders.nodeFinalize

    this.cullPipeline = this.device.createComputePipeline({
      label: "NodeLayer Cull Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: cullWGSL }),
        entryPoint: "cull"
      }
    })
    this.finalizePipeline = this.device.createComputePipeline({
      label: "NodeLayer Finalize Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: finalizeWGSL }),
        entryPoint: "set_args"
      }
    })
  }
}
