import GlyphAtlas from "./GlyphAtlas"
import { EdgeProgram, NodeProgram, TextProgram } from "./programs"

class ProgramManager {
  device: GPUDevice
  format: GPUTextureFormat
  sampleCount: number
  nodeProgram!: NodeProgram
  edgeProgram!: EdgeProgram
  textProgram!: TextProgram
  uniformBindGroupLayout!: GPUBindGroupLayout

  constructor(device: GPUDevice, format: GPUTextureFormat, sampleCount = 4) {
    this.device = device
    this.format = format
    this.sampleCount = sampleCount
  }

  async initialize() {
    this.createUniformBindGroupLayout()
    this.nodeProgram = new NodeProgram(
      this.device,
      this.format,
      this.uniformBindGroupLayout,
      this.sampleCount
    )
    await this.nodeProgram.initialize()
    this.edgeProgram = new EdgeProgram(
      this.device,
      this.format,
      this.uniformBindGroupLayout,
      this.sampleCount
    )
    await this.edgeProgram.initialize()
    const atlas = await GlyphAtlas.create(
      this.device,
      "/atlas/jetbrains-sdf.png",
      "/atlas/jetbrains-sdf.json"
    )
    this.textProgram = new TextProgram(
      this.device,
      this.format,
      this.uniformBindGroupLayout,
      atlas,
      this.sampleCount
    )
    await this.textProgram.initialize()
  }

  private createUniformBindGroupLayout() {
    this.uniformBindGroupLayout = this.device.createBindGroupLayout({
      label: "Uniform Bind Group Layout",
      entries: [
        {
          binding: 0,
          visibility: GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT,
          buffer: { type: "uniform" }
        }
      ]
    })
  }
}

export default ProgramManager
