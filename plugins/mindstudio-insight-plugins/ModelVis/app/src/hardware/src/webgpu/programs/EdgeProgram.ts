import shaders from "../shaders"
import { Program } from "./Program"
import { ALPHA_BLEND, DEPTH_STENCIL_OVERLAY } from "./config"

export class EdgeProgram extends Program {
  sampleCount: number
  maxVertices = 200000
  junctionPipeline?: GPURenderPipeline

  constructor(
    device: GPUDevice,
    format: GPUTextureFormat,
    uniformBindGroupLayout: GPUBindGroupLayout,
    sampleCount = 4
  ) {
    super(device, format, uniformBindGroupLayout)
    this.sampleCount = sampleCount
  }

  async initialize(): Promise<void> {
    this.vertexBuffer = this.createVertexBuffer(this.maxVertices * 14 * 4, "Edge Instance Buffer")
    const shaderModule = this.createShaderModule("Edge Shader", shaders.edge)
    const pipelineLayout = this.device.createPipelineLayout({
      label: "Edge Pipeline Layout",
      bindGroupLayouts: [this.uniformBindGroupLayout]
    })
    this.renderPipeline = this.device.createRenderPipeline({
      label: "Edge Render Pipeline",
      layout: pipelineLayout,
      vertex: {
        module: shaderModule,
        entryPoint: "vs_main",
        buffers: [
          {
            arrayStride: 14 * 4,
            stepMode: "instance",
            attributes: [
              { shaderLocation: 0, offset: 0, format: "float32x2" },
              { shaderLocation: 1, offset: 8, format: "float32x2" },
              { shaderLocation: 2, offset: 16, format: "float32x2" },
              { shaderLocation: 3, offset: 24, format: "float32x2" },
              { shaderLocation: 4, offset: 32, format: "float32x4" },
              { shaderLocation: 5, offset: 48, format: "float32" }
            ]
          }
        ]
      },
      fragment: {
        module: shaderModule,
        entryPoint: "fs_main",
        targets: [{ format: this.format, blend: ALPHA_BLEND }]
      },
      primitive: {
        topology: "triangle-strip",
        stripIndexFormat: "uint32"
      },
      multisample: { count: this.sampleCount },
      depthStencil: DEPTH_STENCIL_OVERLAY
    })

    const junctionShaderModule = this.createShaderModule("Junction Shader", shaders.edgeJunction)
    this.junctionPipeline = this.device.createRenderPipeline({
      label: "Junction Render Pipeline",
      layout: pipelineLayout,
      vertex: {
        module: junctionShaderModule,
        entryPoint: "vs_main",
        buffers: [
          {
            arrayStride: 8 * 4,
            stepMode: "instance",
            attributes: [
              { shaderLocation: 0, offset: 0, format: "float32x2" },
              { shaderLocation: 1, offset: 8, format: "float32x4" },
              { shaderLocation: 2, offset: 24, format: "float32" }
            ]
          }
        ]
      },
      fragment: {
        module: junctionShaderModule,
        entryPoint: "fs_main",
        targets: [{ format: this.format, blend: ALPHA_BLEND }]
      },
      primitive: {
        topology: "triangle-strip",
        stripIndexFormat: "uint32"
      },
      multisample: { count: this.sampleCount },
      depthStencil: DEPTH_STENCIL_OVERLAY
    })
  }

  drawJunctions(params: {
    renderPass: GPURenderPassEncoder
    instanceBuffer: GPUBuffer
    argsBuffer: GPUBuffer
    uniformBindGroup: GPUBindGroup
  }): void {
    if (!this.junctionPipeline) return
    const pipeline = this.renderPipeline
    this.renderPipeline = this.junctionPipeline
    super.drawIndirect(params)
    this.renderPipeline = pipeline
  }
}
