import { hexToRgba, processEdgesWithHighlight } from "shared"
import type { LayerData, LayerStyle, PaintContext } from "shared"
import type { EdgeProgram } from "../programs"
import shaders from "../shaders"
import { Layer } from "./Layer"

export class EdgeLayer extends Layer {
  readonly type = "edge"

  uniformBindGroup: GPUBindGroup
  edgeDataBuffer?: GPUBuffer
  gpuInstanceBuffer?: GPUBuffer
  gpuCounterBuffer?: GPUBuffer
  gpuArgsBuffer?: GPUBuffer
  cullPipeline?: GPUComputePipeline
  finalizePipeline?: GPUComputePipeline
  cullBindGroup?: GPUBindGroup
  finalizeBindGroup?: GPUBindGroup
  gpuCapacity = 0
  cullWGSize = 128

  junctionDataBuffer?: GPUBuffer
  junctionInstanceBuffer?: GPUBuffer
  junctionCounterBuffer?: GPUBuffer
  junctionArgsBuffer?: GPUBuffer
  junctionCullPipeline?: GPUComputePipeline
  junctionFinalizePipeline?: GPUComputePipeline
  junctionCullBindGroup?: GPUBindGroup
  junctionFinalizeBindGroup?: GPUBindGroup
  junctionCapacity = 0

  constructor(
    device: GPUDevice,
    private edgeProgram: EdgeProgram,
    private uniformBuffer: GPUBuffer
  ) {
    super(device)
    this.uniformBindGroup = this.device.createBindGroup({
      layout: this.edgeProgram.uniformBindGroupLayout,
      entries: [{ binding: 0, resource: { buffer: this.uniformBuffer } }]
    })
  }

  render(renderPass: GPURenderPassEncoder, data: LayerData, options: PaintContext) {
    if (!data.edges || data.edges.length === 0) return
    if (options.transform.scale < 0.4) return
    if (this.gpuInstanceBuffer && this.gpuArgsBuffer) {
      this.edgeProgram.drawIndirect({
        renderPass,
        instanceBuffer: this.gpuInstanceBuffer,
        argsBuffer: this.gpuArgsBuffer,
        uniformBindGroup: this.uniformBindGroup
      })
    }
    if (this.junctionInstanceBuffer && this.junctionArgsBuffer) {
      this.edgeProgram.drawJunctions({
        renderPass,
        instanceBuffer: this.junctionInstanceBuffer,
        argsBuffer: this.junctionArgsBuffer,
        uniformBindGroup: this.uniformBindGroup
      })
    }
    return
  }

  prepareGPUCull(data: LayerData, style: LayerStyle, options: PaintContext) {
    const edges = data.edges ?? []
    if (edges.length === 0) return
    if (options.transform.scale < 0.4) return

    const { bezierCurves, junctions } = processEdgesWithHighlight(edges, options.highlightStyle)

    const curveCount = Math.max(1, bezierCurves.length)
    if (!this.gpuInstanceBuffer || this.gpuCapacity < curveCount)
      this.createOrResizeGpuBuffers(curveCount)
    if (!this.cullPipeline || !this.finalizePipeline) this.buildComputePipelines()

    const packed = new Float32Array(curveCount * 14)
    for (let i = 0; i < bezierCurves.length; i++) {
      const curve = bezierCurves[i]
      const c = hexToRgba(curve.color)
      const o = i * 14
      packed[o + 0] = curve.p0.x
      packed[o + 1] = curve.p0.y
      packed[o + 2] = curve.c1.x
      packed[o + 3] = curve.c1.y
      packed[o + 4] = curve.c2.x
      packed[o + 5] = curve.c2.y
      packed[o + 6] = curve.p1.x
      packed[o + 7] = curve.p1.y
      packed[o + 8] = c[0]
      packed[o + 9] = c[1]
      packed[o + 10] = c[2]
      packed[o + 11] = c[3]
      packed[o + 12] = curve.width
      packed[o + 13] = 0
    }

    this.device.queue.writeBuffer(this.edgeDataBuffer!, 0, packed)
    const u32 = new Uint32Array(4)
    u32[0] = 256
    u32[1] = 0
    u32[2] = curveCount >>> 0
    u32[3] = 0
    this.device.queue.writeBuffer(this.gpuCounterBuffer!, 0, u32.subarray(1, 2))
    this.device.queue.writeBuffer(this.gpuArgsBuffer!, 0, u32)
    this.cullBindGroup = this.device.createBindGroup({
      layout: this.cullPipeline?.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: this.uniformBuffer } },
        { binding: 1, resource: { buffer: this.edgeDataBuffer! } },
        { binding: 2, resource: { buffer: this.gpuInstanceBuffer! } },
        { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
        { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
      ]
    })
    this.finalizeBindGroup = this.device.createBindGroup({
      layout: this.finalizePipeline?.getBindGroupLayout(0),
      entries: [
        { binding: 3, resource: { buffer: this.gpuCounterBuffer! } },
        { binding: 4, resource: { buffer: this.gpuArgsBuffer! } }
      ]
    })

    const junctionCount = Math.max(1, junctions.length)
    if (!this.junctionInstanceBuffer || this.junctionCapacity < junctionCount)
      this.createOrResizeJunctionBuffers(junctionCount)
    if (!this.junctionCullPipeline || !this.junctionFinalizePipeline) this.buildJunctionPipelines()

    const junctionPacked = new Float32Array(junctionCount * 8)
    for (let i = 0; i < junctions.length; i++) {
      const j = junctions[i]
      const c = hexToRgba(j.color)
      const o = i * 8
      junctionPacked[o + 0] = j.center.x
      junctionPacked[o + 1] = j.center.y
      junctionPacked[o + 2] = c[0]
      junctionPacked[o + 3] = c[1]
      junctionPacked[o + 4] = c[2]
      junctionPacked[o + 5] = c[3]
      junctionPacked[o + 6] = j.width
      junctionPacked[o + 7] = 0
    }

    this.device.queue.writeBuffer(this.junctionDataBuffer!, 0, junctionPacked)
    const junctionU32 = new Uint32Array(4)
    junctionU32[0] = 32
    junctionU32[1] = 0
    junctionU32[2] = junctionCount >>> 0
    junctionU32[3] = 0
    this.device.queue.writeBuffer(this.junctionCounterBuffer!, 0, junctionU32.subarray(1, 2))
    this.device.queue.writeBuffer(this.junctionArgsBuffer!, 0, junctionU32)

    this.junctionCullBindGroup = this.device.createBindGroup({
      layout: this.junctionCullPipeline?.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: this.uniformBuffer } },
        { binding: 1, resource: { buffer: this.junctionDataBuffer! } },
        {
          binding: 2,
          resource: { buffer: this.junctionInstanceBuffer! }
        },
        {
          binding: 3,
          resource: { buffer: this.junctionCounterBuffer! }
        },
        { binding: 4, resource: { buffer: this.junctionArgsBuffer! } }
      ]
    })

    this.junctionFinalizeBindGroup = this.device.createBindGroup({
      layout: this.junctionFinalizePipeline?.getBindGroupLayout(0),
      entries: [
        {
          binding: 3,
          resource: { buffer: this.junctionCounterBuffer! }
        },
        { binding: 4, resource: { buffer: this.junctionArgsBuffer! } }
      ]
    })
  }

  executeGPUCull(commandEncoder: GPUCommandEncoder) {
    if (!this.cullPipeline || !this.cullBindGroup || !this.finalizePipeline) return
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

    if (!this.junctionCullPipeline || !this.junctionCullBindGroup || !this.junctionFinalizePipeline)
      return
    const junctionPass = commandEncoder.beginComputePass()
    junctionPass.setPipeline(this.junctionCullPipeline)
    junctionPass.setBindGroup(0, this.junctionCullBindGroup)
    const junctionWorkgroups = Math.ceil(Math.max(1, this.junctionCapacity) / WG)
    junctionPass.dispatchWorkgroups(junctionWorkgroups)
    junctionPass.end()
    const junctionFinalize = commandEncoder.beginComputePass()
    junctionFinalize.setPipeline(this.junctionFinalizePipeline)
    junctionFinalize.setBindGroup(0, this.junctionFinalizeBindGroup!)
    junctionFinalize.dispatchWorkgroups(1)
    junctionFinalize.end()
  }

  private createOrResizeGpuBuffers(capacity: number) {
    const inBytes = capacity * 14 * 4
    if (!this.edgeDataBuffer || this.gpuCapacity < capacity) {
      this.edgeDataBuffer?.destroy()
      this.edgeDataBuffer = this.device.createBuffer({
        label: "EdgeLayer EdgeData",
        size: inBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    const instanceBytes = capacity * 14 * 4
    if (!this.gpuInstanceBuffer || this.gpuCapacity < capacity) {
      this.gpuInstanceBuffer?.destroy()
      this.gpuInstanceBuffer = this.device.createBuffer({
        label: "EdgeLayer InstanceBuffer",
        size: instanceBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
      })
    }
    if (!this.gpuCounterBuffer) {
      this.gpuCounterBuffer = this.device.createBuffer({
        label: "EdgeLayer Counter",
        size: 4,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    if (!this.gpuArgsBuffer) {
      this.gpuArgsBuffer = this.device.createBuffer({
        label: "EdgeLayer IndirectArgs",
        size: 16,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
      })
    }
    this.gpuCapacity = capacity
  }

  private createOrResizeJunctionBuffers(capacity: number) {
    const inBytes = capacity * 8 * 4
    if (!this.junctionDataBuffer || this.junctionCapacity < capacity) {
      this.junctionDataBuffer?.destroy()
      this.junctionDataBuffer = this.device.createBuffer({
        label: "EdgeLayer JunctionData",
        size: inBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    const instanceBytes = capacity * 8 * 4
    if (!this.junctionInstanceBuffer || this.junctionCapacity < capacity) {
      this.junctionInstanceBuffer?.destroy()
      this.junctionInstanceBuffer = this.device.createBuffer({
        label: "EdgeLayer JunctionInstanceBuffer",
        size: instanceBytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX
      })
    }
    if (!this.junctionCounterBuffer) {
      this.junctionCounterBuffer = this.device.createBuffer({
        label: "EdgeLayer JunctionCounter",
        size: 4,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      })
    }
    if (!this.junctionArgsBuffer) {
      this.junctionArgsBuffer = this.device.createBuffer({
        label: "EdgeLayer JunctionIndirectArgs",
        size: 16,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST
      })
    }
    this.junctionCapacity = capacity
  }

  private buildComputePipelines() {
    const cullWGSL = shaders.edgeCull.replace("WORKGROUP_SIZE", this.cullWGSize.toString())
    const finalizeWGSL = shaders.edgeFinalize

    this.cullPipeline = this.device.createComputePipeline({
      label: "EdgeLayer Cull Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: cullWGSL }),
        entryPoint: "cull"
      }
    })
    this.finalizePipeline = this.device.createComputePipeline({
      label: "EdgeLayer Finalize Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: finalizeWGSL }),
        entryPoint: "set_args"
      }
    })
  }

  private buildJunctionPipelines() {
    const junctionCullWGSL = shaders.edgeJunctionCull.replace(
      "WORKGROUP_SIZE",
      this.cullWGSize.toString()
    )
    const junctionFinalizeWGSL = shaders.edgeJunctionFinalize

    this.junctionCullPipeline = this.device.createComputePipeline({
      label: "EdgeLayer Junction Cull Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: junctionCullWGSL }),
        entryPoint: "cull"
      }
    })

    this.junctionFinalizePipeline = this.device.createComputePipeline({
      label: "EdgeLayer Junction Finalize Pipeline",
      layout: "auto",
      compute: {
        module: this.device.createShaderModule({ code: junctionFinalizeWGSL }),
        entryPoint: "set_args"
      }
    })
  }
}
