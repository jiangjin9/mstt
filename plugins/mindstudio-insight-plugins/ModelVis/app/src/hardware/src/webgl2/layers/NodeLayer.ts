import { hexToRgba } from "shared"
import { Quadtree, RTree, UniformGrid } from "shared"
import type { SpatialIndex, SpatialIndexType } from "shared"
import type { LayerData, LayerStyle, Node, PaintContext, Transform, Viewport } from "shared"
import { rectIntersectsScreen } from "shared"
import type { NodeProgram } from "../programs"
import { Layer } from "./Layer"

const rectIntersectsWithStroke = (
  x: number,
  y: number,
  w: number,
  h: number,
  strokeWidthPx: number,
  transform: Transform,
  viewport: Viewport
): boolean => {
  const expand = strokeWidthPx / transform.scale
  const posE_x = x - expand
  const posE_y = y - expand
  const sizeE_w = w + 2.0 * expand
  const sizeE_h = h + 2.0 * expand

  return rectIntersectsScreen(posE_x, posE_y, sizeE_w, sizeE_h, transform, viewport)
}

export class NodeLayer extends Layer {
  readonly type = "node"

  nodeProgram: NodeProgram
  instanceData: Float32Array
  maxCapacity = 100000
  uniformData: Float32Array
  spatialIndex: SpatialIndex<Node> | null = null
  spatialIndexType: SpatialIndexType
  cachedNodes: Node[] = []

  constructor(
    gl: WebGL2RenderingContext,
    nodeProgram: NodeProgram,
    uniformData: Float32Array,
    spatialIndexType: SpatialIndexType = "uniform-grid"
  ) {
    super(gl)
    this.nodeProgram = nodeProgram
    this.instanceData = new Float32Array(this.maxCapacity * 2 * 14)
    this.uniformData = uniformData
    this.spatialIndexType = spatialIndexType
    this.createSpatialIndex()
  }

  private createSpatialIndex(): void {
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

  private updateSpatialIndex(nodes: Node[]): void {
    if (!this.spatialIndex) return
    if (this.cachedNodes !== nodes) {
      this.cachedNodes = nodes
      this.spatialIndex.build(nodes)
    }
  }

  render(data: LayerData, style: LayerStyle, options: PaintContext) {
    const allNodes = data.nodes ?? []
    if (!allNodes.length) return

    this.updateSpatialIndex(allNodes)

    const paint = style.paint
    const strokeColorDefault = paint["node-stroke-color"]
    const strokeWidthDefault = paint["node-stroke-width"]
    const colorDefault = paint["node-color"]
    const cornerRadiusDefault = paint["node-corner-radius"]
    const { transform, viewport } = options

    let nodes: Node[]
    if (this.spatialIndex) {
      const worldViewport = {
        x: -transform.x / transform.scale,
        y: -transform.y / transform.scale,
        width: viewport.width / transform.scale,
        height: viewport.height / transform.scale
      }
      nodes = this.spatialIndex.query(worldViewport)
    } else {
      nodes = allNodes
    }

    let writeIdx = 0

    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i]
      const visibleFill = rectIntersectsScreen(n.x, n.y, n.width, n.height, transform, viewport)
      const visibleStroke = rectIntersectsWithStroke(
        n.x,
        n.y,
        n.width,
        n.height,
        n.strokeWidth ?? strokeWidthDefault,
        transform,
        viewport
      )
      if (!(visibleFill || visibleStroke)) continue
      const base = i / Math.max(1, nodes.length)
      const zFill = Math.max(0, Math.min(1, base + 1e-4))
      const zStroke = Math.max(0, Math.min(1, base - 1e-4))
      if (visibleFill) {
        const [r, g, b, a] = hexToRgba(n.color ?? colorDefault)
        const o = writeIdx * 14
        this.instanceData[o + 0] = n.x
        this.instanceData[o + 1] = n.y
        this.instanceData[o + 2] = n.width
        this.instanceData[o + 3] = n.height
        this.instanceData[o + 4] = r
        this.instanceData[o + 5] = g
        this.instanceData[o + 6] = b
        this.instanceData[o + 7] = a
        this.instanceData[o + 8] = 0
        this.instanceData[o + 9] = 0
        this.instanceData[o + 10] = 0
        this.instanceData[o + 11] = 0
        this.instanceData[o + 12] = n.cornerRadius ?? cornerRadiusDefault
        this.instanceData[o + 13] = zFill
        writeIdx++
      }
      if (visibleStroke) {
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

        const [r, g, b, a] = hexToRgba(strokeColor)
        const o = writeIdx * 14
        this.instanceData[o + 0] = n.x
        this.instanceData[o + 1] = n.y
        this.instanceData[o + 2] = n.width
        this.instanceData[o + 3] = n.height
        this.instanceData[o + 4] = r
        this.instanceData[o + 5] = g
        this.instanceData[o + 6] = b
        this.instanceData[o + 7] = a
        this.instanceData[o + 8] = strokeWidth
        this.instanceData[o + 9] = strokeDash0
        this.instanceData[o + 10] = strokeDash1
        this.instanceData[o + 11] = 1.0
        this.instanceData[o + 12] = n.cornerRadius ?? cornerRadiusDefault
        this.instanceData[o + 13] = zStroke
        writeIdx++
      }
    }
    if (writeIdx === 0) return
    const gl = this.gl
    gl.bindBuffer(gl.ARRAY_BUFFER, this.nodeProgram.instanceBuffer)
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.instanceData, 0, writeIdx * 14)

    this.nodeProgram.draw({ instanceCount: writeIdx, uniformData: this.uniformData })
  }
}
