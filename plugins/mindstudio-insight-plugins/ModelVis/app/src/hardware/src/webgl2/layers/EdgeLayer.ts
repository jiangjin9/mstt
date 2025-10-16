import { hexToRgba } from "shared"
import type { LayerData, LayerStyle, PaintContext, Point, Transform, Viewport } from "shared"
import { processEdgesWithHighlight } from "shared/edge-processing"
import type { EdgeProgram } from "../programs"
import { Layer } from "./Layer"

type BoundingBox = {
  minX: number
  minY: number
  maxX: number
  maxY: number
}

const bezierBoundingBox = (p0: Point, c1: Point, c2: Point, p1: Point): BoundingBox => {
  let minX = Math.min(p0.x, p1.x)
  let maxX = Math.max(p0.x, p1.x)
  let minY = Math.min(p0.y, p1.y)
  let maxY = Math.max(p0.y, p1.y)
  minX = Math.min(minX, c1.x)
  maxX = Math.max(maxX, c1.x)
  minY = Math.min(minY, c1.y)
  maxY = Math.max(maxY, c1.y)
  minX = Math.min(minX, c2.x)
  maxX = Math.max(maxX, c2.x)
  minY = Math.min(minY, c2.y)
  maxY = Math.max(maxY, c2.y)

  return { minX, minY, maxX, maxY }
}

const boxIntersectsScreen = (
  bbox: BoundingBox,
  expandPx: number,
  transform: Transform,
  viewport: Viewport
): boolean => {
  const minX = bbox.minX * transform.scale + transform.x
  const minY = bbox.minY * transform.scale + transform.y
  const maxX = bbox.maxX * transform.scale + transform.x
  const maxY = bbox.maxY * transform.scale + transform.y
  const mn_x = Math.min(minX, maxX)
  const mn_y = Math.min(minY, maxY)
  const mx_x = Math.max(minX, maxX)
  const mx_y = Math.max(minY, maxY)
  const margin = expandPx + 100
  const screenMinX = -margin
  const screenMaxX = viewport.width + margin
  const screenMinY = -margin
  const screenMaxY = viewport.height + margin

  const disjoint =
    mx_x <= screenMinX || mn_x >= screenMaxX || mx_y <= screenMinY || mn_y >= screenMaxY

  return !disjoint
}

const circleIntersectsScreen = (
  center: Point,
  radius: number,
  transform: any,
  viewport: any
): boolean => {
  const centerX = center.x * transform.scale + transform.x
  const centerY = center.y * transform.scale + transform.y
  const margin = 100
  const screenMinX = -margin
  const screenMaxX = viewport.width + margin
  const screenMinY = -margin
  const screenMaxY = viewport.height + margin
  const closestX = Math.max(screenMinX, Math.min(centerX, screenMaxX))
  const closestY = Math.max(screenMinY, Math.min(centerY, screenMaxY))
  const dx = centerX - closestX
  const dy = centerY - closestY
  const dist = Math.sqrt(dx * dx + dy * dy)

  return dist <= radius + margin
}

export class EdgeLayer extends Layer {
  readonly type = "edge"

  edgeProgram: EdgeProgram
  edgeInstanceData: Float32Array
  junctionInstanceData: Float32Array
  maxCapacity = 200000
  uniformData: Float32Array

  constructor(gl: WebGL2RenderingContext, edgeProgram: EdgeProgram, uniformData: Float32Array) {
    super(gl)
    this.edgeProgram = edgeProgram
    this.edgeInstanceData = new Float32Array(this.maxCapacity * 14)
    this.junctionInstanceData = new Float32Array(this.maxCapacity * 8)
    this.uniformData = uniformData
  }

  render(data: LayerData, style: LayerStyle, options: PaintContext) {
    const { transform, viewport } = options
    const edges = data.edges ?? []
    if (!edges.length || transform.scale < 0.4) return

    const { bezierCurves, junctions } = processEdgesWithHighlight(edges, options.highlightStyle)

    let edgeWriteIdx = 0
    for (let i = 0; i < bezierCurves.length; i++) {
      const curve = bezierCurves[i]
      const widthPx = Math.max(0.5, Math.min(64.0, curve.width * transform.scale))
      const bbox = bezierBoundingBox(curve.p0, curve.c1, curve.c2, curve.p1)
      if (!boxIntersectsScreen(bbox, widthPx, transform, viewport)) continue
      const c = hexToRgba(curve.color)
      const o = edgeWriteIdx * 14
      this.edgeInstanceData[o + 0] = curve.p0.x
      this.edgeInstanceData[o + 1] = curve.p0.y
      this.edgeInstanceData[o + 2] = curve.c1.x
      this.edgeInstanceData[o + 3] = curve.c1.y
      this.edgeInstanceData[o + 4] = curve.c2.x
      this.edgeInstanceData[o + 5] = curve.c2.y
      this.edgeInstanceData[o + 6] = curve.p1.x
      this.edgeInstanceData[o + 7] = curve.p1.y
      this.edgeInstanceData[o + 8] = c[0]
      this.edgeInstanceData[o + 9] = c[1]
      this.edgeInstanceData[o + 10] = c[2]
      this.edgeInstanceData[o + 11] = c[3]
      this.edgeInstanceData[o + 12] = widthPx
      this.edgeInstanceData[o + 13] = 0
      edgeWriteIdx++
    }
    let junctionWriteIdx = 0
    for (let i = 0; i < junctions.length; i++) {
      const j = junctions[i]
      const radiusPx = j.width * transform.scale * 0.5
      if (!circleIntersectsScreen(j.center, radiusPx, transform, viewport)) continue
      const c = hexToRgba(j.color)
      const o = junctionWriteIdx * 8
      this.junctionInstanceData[o + 0] = j.center.x
      this.junctionInstanceData[o + 1] = j.center.y
      this.junctionInstanceData[o + 2] = c[0]
      this.junctionInstanceData[o + 3] = c[1]
      this.junctionInstanceData[o + 4] = c[2]
      this.junctionInstanceData[o + 5] = c[3]
      this.junctionInstanceData[o + 6] = radiusPx
      this.junctionInstanceData[o + 7] = 0
      junctionWriteIdx++
    }

    const gl = this.gl
    if (edgeWriteIdx > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.edgeProgram.instanceBuffer)
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.edgeInstanceData, 0, edgeWriteIdx * 14)
      this.edgeProgram.draw({
        instanceCount: edgeWriteIdx,
        uniformData: this.uniformData
      })
    }
    if (junctionWriteIdx > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.edgeProgram.junctionBuffer)
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.junctionInstanceData, 0, junctionWriteIdx * 8)
      this.edgeProgram.drawJunctions({
        instanceCount: junctionWriteIdx,
        uniformData: this.uniformData
      })
    }
  }
}
