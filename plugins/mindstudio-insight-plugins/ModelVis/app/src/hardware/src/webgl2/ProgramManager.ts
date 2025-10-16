import GlyphAtlas from "./GlyphAtlas"
import { EdgeProgram, NodeProgram, TextProgram } from "./programs"

class ProgramManager {
  gl: WebGL2RenderingContext
  nodeProgram!: NodeProgram
  edgeProgram!: EdgeProgram
  textProgram!: TextProgram

  constructor(gl: WebGL2RenderingContext) {
    this.gl = gl
  }

  async initialize() {
    this.nodeProgram = new NodeProgram(this.gl)
    await this.nodeProgram.initialize()
    this.edgeProgram = new EdgeProgram(this.gl)
    await this.edgeProgram.initialize()
    const atlas = await GlyphAtlas.create(
      this.gl,
      "/atlas/jetbrains-sdf.png",
      "/atlas/jetbrains-sdf.json"
    )
    this.textProgram = new TextProgram(this.gl, atlas)
    await this.textProgram.initialize()
  }
}

export default ProgramManager
