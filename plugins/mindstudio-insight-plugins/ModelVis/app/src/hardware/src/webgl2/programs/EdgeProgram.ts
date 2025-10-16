import shaders from "../shaders"
import { Program } from "./Program"

export class EdgeProgram extends Program {
  maxVertices = 200000
  junctionProgram?: WebGLProgram
  junctionVAO?: WebGLVertexArrayObject
  junctionBuffer?: WebGLBuffer
  uniformLoc: Record<string, WebGLUniformLocation | null> = {}
  junctionUniformLoc: Record<string, WebGLUniformLocation | null> = {}

  async initialize() {
    const gl = this.gl
    this.instanceBuffer = this.createBuffer(this.maxVertices * 14 * 4)
    const { vertexShader, fragmentShader } = shaders.edge
    this.program = this.createProgram(vertexShader, fragmentShader)
    this.uniformLoc.uScale = gl.getUniformLocation(this.program, "uScale")
    this.uniformLoc.uTranslate = gl.getUniformLocation(this.program, "uTranslate")
    this.uniformLoc.uResolution = gl.getUniformLocation(this.program, "uResolution")
    this.vao = gl.createVertexArray()!
    gl.bindVertexArray(this.vao)
    gl.bindBuffer(gl.ARRAY_BUFFER, this.instanceBuffer)
    const stride = 14 * 4
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, stride, 0)
    gl.vertexAttribDivisor(0, 1)
    gl.enableVertexAttribArray(1)
    gl.vertexAttribPointer(1, 2, gl.FLOAT, false, stride, 8)
    gl.vertexAttribDivisor(1, 1)
    gl.enableVertexAttribArray(2)
    gl.vertexAttribPointer(2, 2, gl.FLOAT, false, stride, 16)
    gl.vertexAttribDivisor(2, 1)
    gl.enableVertexAttribArray(3)
    gl.vertexAttribPointer(3, 2, gl.FLOAT, false, stride, 24)
    gl.vertexAttribDivisor(3, 1)
    gl.enableVertexAttribArray(4)
    gl.vertexAttribPointer(4, 4, gl.FLOAT, false, stride, 32)
    gl.vertexAttribDivisor(4, 1)
    gl.enableVertexAttribArray(5)
    gl.vertexAttribPointer(5, 1, gl.FLOAT, false, stride, 48)
    gl.vertexAttribDivisor(5, 1)
    gl.bindVertexArray(null)
    const { vertexShader: junctionVS, fragmentShader: junctionFS } = shaders.edgeJunction
    this.junctionProgram = this.createProgram(junctionVS, junctionFS)
    this.junctionUniformLoc.uScale = gl.getUniformLocation(this.junctionProgram, "uScale")
    this.junctionUniformLoc.uTranslate = gl.getUniformLocation(this.junctionProgram, "uTranslate")
    this.junctionUniformLoc.uResolution = gl.getUniformLocation(this.junctionProgram, "uResolution")
    this.junctionBuffer = this.createBuffer(this.maxVertices * 8 * 4)
    this.junctionVAO = gl.createVertexArray()!
    gl.bindVertexArray(this.junctionVAO)
    gl.bindBuffer(gl.ARRAY_BUFFER, this.junctionBuffer)
    const junctionStride = 8 * 4
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, junctionStride, 0)
    gl.vertexAttribDivisor(0, 1)
    gl.enableVertexAttribArray(1)
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, junctionStride, 8)
    gl.vertexAttribDivisor(1, 1)
    gl.enableVertexAttribArray(2)
    gl.vertexAttribPointer(2, 1, gl.FLOAT, false, junctionStride, 24)
    gl.vertexAttribDivisor(2, 1)
    gl.bindVertexArray(null)
  }

  draw(params: {
    instanceCount: number
    uniformData: Float32Array
  }) {
    const gl = this.gl
    const { instanceCount, uniformData } = params
    gl.useProgram(this.program)
    gl.uniform2f(this.uniformLoc.uScale, uniformData[0], uniformData[1])
    gl.uniform2f(this.uniformLoc.uTranslate, uniformData[8], uniformData[9])
    gl.uniform2f(this.uniformLoc.uResolution, uniformData[12], uniformData[13])
    gl.bindVertexArray(this.vao)
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 256, instanceCount)
    gl.bindVertexArray(null)
  }

  drawJunctions(params: {
    instanceCount: number
    uniformData: Float32Array
  }) {
    if (!this.junctionProgram || !this.junctionVAO) return
    const gl = this.gl
    const { instanceCount, uniformData } = params
    gl.useProgram(this.junctionProgram)
    gl.uniform2f(this.junctionUniformLoc.uScale, uniformData[0], uniformData[1])
    gl.uniform2f(this.junctionUniformLoc.uTranslate, uniformData[8], uniformData[9])
    gl.uniform2f(this.junctionUniformLoc.uResolution, uniformData[12], uniformData[13])
    gl.bindVertexArray(this.junctionVAO)
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 32, instanceCount)
    gl.bindVertexArray(null)
  }
}
