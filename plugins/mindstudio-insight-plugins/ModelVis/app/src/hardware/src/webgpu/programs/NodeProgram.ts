import shaders from "../shaders"
import { Program } from "./Program"
import { DEPTH_STENCIL_NORMAL } from "./config"

export class NodeProgram extends Program {
  sampleCount: number
  maxNodes = 100000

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
    this.vertexBuffer = this.createVertexBuffer(
      this.maxNodes * 14 * 4,
      "Node Unified Vertex Buffer"
    )
    const shaderModule = this.createShaderModule("Node Shader", shaders.node)
    const pipelineLayout = this.device.createPipelineLayout({
      label: "Node Pipeline Layout",
      bindGroupLayouts: [this.uniformBindGroupLayout]
    })
    this.renderPipeline = this.device.createRenderPipeline({
      label: "Node Render Pipeline",
      layout: pipelineLayout,
      vertex: {
        module: shaderModule,
        entryPoint: "vs_main",
        buffers: [
          {
            arrayStride: 14 * 4,
            stepMode: "instance",
            attributes: [
              {
                shaderLocation: 0,
                offset: 0,
                format: "float32x2"
              },
              {
                shaderLocation: 1,
                offset: 8,
                format: "float32x2"
              },
              {
                shaderLocation: 2,
                offset: 16,
                format: "float32x4"
              },
              { shaderLocation: 3, offset: 32, format: "float32" },
              { shaderLocation: 4, offset: 36, format: "float32" },
              { shaderLocation: 5, offset: 40, format: "float32" },
              { shaderLocation: 6, offset: 44, format: "float32" },
              { shaderLocation: 7, offset: 48, format: "float32" },
              { shaderLocation: 8, offset: 52, format: "float32" }
            ]
          }
        ]
      },
      fragment: {
        module: shaderModule,
        entryPoint: "fs_main",
        targets: [{ format: this.format }]
      },
      primitive: {
        topology: "triangle-list"
      },
      multisample: { count: this.sampleCount },
      depthStencil: DEPTH_STENCIL_NORMAL
    })
  }
}
