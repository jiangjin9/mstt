import type {
  BackendType,
  GraphStyle,
  HighlightStyle,
  HitTestOptions,
  HitTestResult,
  LayerData,
  RendererOptions,
  Transform
} from "../shared"
import { DefaultStyle, mergeStyle } from "../shared"
import { HitTester } from "../shared/HitTester"
import { InteractionEvent, Interactions } from "../shared/Interactions"
import type { Renderer } from "../shared/Renderer"
import { SelectionManager } from "../shared/SelectionManager"
import Painter from "./Painter"
import type { NodeLayer } from "./layers"

export class WebGPURenderer implements Renderer {
  readonly backend: BackendType = "webgpu"
  readonly canvas: HTMLCanvasElement
  readonly devicePixelRatio: number
  interactions?: Interactions
  hitTester?: HitTester
  selectionManager: SelectionManager

  painter!: Painter
  data?: LayerData
  style: GraphStyle = DefaultStyle
  highlightStyle?: HighlightStyle
  resizeObserver?: ResizeObserver
  rafPending = false
  minScale: number
  maxScale: number
  theme: Theme = "light"

  constructor(canvas: HTMLCanvasElement, devicePixelRatio: number, options: RendererOptions = {}) {
    this.canvas = canvas
    this.devicePixelRatio = devicePixelRatio
    this.minScale = options.minScale ?? 0.1
    this.maxScale = options.maxScale ?? 5
    this.selectionManager = new SelectionManager({ multiSelect: true })

    if (options.enableInteractions !== false) {
      this.interactions = new Interactions(canvas, {
        zoom: {
          enabled: true,
          minScale: this.minScale,
          maxScale: this.maxScale
        }
      })
      // this.interactions.on(InteractionEvent.TransformChange, () => this.requestRender())
    }

    // this.canvas.addEventListener("click", this.handleClick)
    // this.canvas.addEventListener("mousemove", this.handleMouseMove)
  }

  async initialize(): Promise<void> {
    this.painter = new Painter(this.canvas)
    await this.painter.initialize()

    const nodeLayer = this.painter.layers.get("nodes") as NodeLayer
    if (nodeLayer) {
      const edges = this.data?.edges ?? []
      const nodes = this.data?.nodes ?? []
      this.hitTester = new HitTester(nodes, edges)
    }

    // this.resizeObserver = new ResizeObserver(() => {
    //   this.updateCanvasSize()
    //   this.requestRender()
    // })
    // this.resizeObserver.observe(this.canvas)
    // this.updateCanvasSize()
  }

  setData(data: LayerData): this {
    this.data = data
    if (this.hitTester) {
      this.hitTester.updateNodeData(this.data.nodes ?? [])
      this.hitTester.updateEdgeData(this.data?.edges ?? [])
    }
    this.renderFrame(["edges", "nodes", "node-labels", "cluster", "fsg", "highlightNodes", "highlightEdges"])
    return this
  }

  setHighlightData(HighlightData: HitTestResult[]): this {
    this.data.highlightNodes = [];
    this.data.highlightEdges = [];
    HighlightData.forEach(item => {
      const { type, data } = item
      if (type === "node") {
        this.data.highlightNodes.push(data)
      } else if (type === "edge") {
        this.data.highlightEdges.push(data)
      }
    })
    this.renderFrame(["highlightNodes", "highlightEdges"])
    return this
  }

  setFsgData(fsgData): this {
    this.data.fsg = fsgData
    this.requestRender(["fsg"])
    return this
  }

  setDynamicNodes(dynamicNodes): this {
    this.data.markDynamic = dynamicNodes.length > 0 ? true : false
    this.renderFrame(["nodes"])
    return this
  }

  setTheme(theme: Theme): this {
    this.theme = theme
    this.renderFrame(["nodes", "node-labels", "cluster"])
    return this
  }

  setTransform(transform: Partial<Transform>, notify = true): this {
    this.interactions?.setTransform(transform, notify)
    this.requestRender([])
    return this
  }

  getTransform(): Transform {
    return this.interactions?.getTransform() ?? { x: 0, y: 0, scale: 1 }
  }

  setStyle(style: GraphStyle): this {
    this.style = mergeStyle(style)
    return this
  }

  // setHighlightStyle(style: HighlightStyle): this {
  //   this.highlightStyle = style
  //   return this
  // }

  // fitBounds(padding = 80): this {
  //   if (!this.data?.nodes || this.data.nodes.length === 0) return this
  //   const nodes = this.data.nodes
  //   let minX = Number.POSITIVE_INFINITY
  //   let minY = Number.POSITIVE_INFINITY
  //   let maxX = Number.NEGATIVE_INFINITY
  //   let maxY = Number.NEGATIVE_INFINITY

  //   for (const node of nodes) {
  //     if (node.x < minX) minX = node.x
  //     if (node.y < minY) minY = node.y
  //     const rx = node.x + node.width
  //     const by = node.y + node.height
  //     if (rx > maxX) maxX = rx
  //     if (by > maxY) maxY = by
  //   }

  //   const dataW = Math.max(1, maxX - minX)
  //   const dataH = Math.max(1, maxY - minY)
  //   const vpW = this.canvas.width / this.devicePixelRatio
  //   const vpH = this.canvas.height / this.devicePixelRatio
  //   const scale = Math.min((vpW - 2 * padding) / dataW, (vpH - 2 * padding) / dataH)
  //   const clampedScale = Math.max(this.minScale, Math.min(this.maxScale, scale))
  //   const x = padding - minX * clampedScale
  //   const y = padding - minY * clampedScale

  //   this.interactions?.setTransform({ x, y, scale: clampedScale }, false)
  //   this.requestRender()
  //   return this
  // }

  requestRender(updataList): void {
    if (this.rafPending) return
    this.rafPending = true
    requestAnimationFrame(() => {
      this.rafPending = false
      this.renderFrame(updataList)
    })
  }

  queryAtPoint(screenX: number, screenY: number, options?: HitTestOptions): HitTestResult[] {
    if (!this.hitTester || !this.interactions) return []
    const transform = this.interactions.getTransform()
    return this.hitTester.queryAtPoint(screenX, screenY, transform, options)
  }

  destroy(): void {
    // this.canvas.removeEventListener("click", this.handleClick)
    // this.canvas.removeEventListener("mousemove", this.handleMouseMove)
    // this.interactions?.destroy()
    // this.resizeObserver?.disconnect()
  }

  // handleMouseMove = (event: MouseEvent) => {
  //   const rect = this.canvas.getBoundingClientRect()
  //   const x = event.clientX - rect.left
  //   const y = event.clientY - rect.top
  //   const hits = this.queryAtPoint(x, y)

  //   let needsRender = false

  //   if (hits.length > 0) {
  //     const hit = hits[0]
  //     if (hit.type === "node") {
  //       if (this.selectionManager.getHoveredNodeId() !== hit.id) {
  //         this.selectionManager.setHoveredNode(hit.id)
  //         this.selectionManager.setHoveredEdge(null)
  //         needsRender = true
  //       }
  //     } else if (hit.type === "edge") {
  //       if (this.selectionManager.getHoveredEdgeId() !== hit.id) {
  //         this.selectionManager.setHoveredEdge(hit.id)
  //         this.selectionManager.setHoveredNode(null)
  //         needsRender = true
  //       }
  //     }
  //   } else {
  //     if (
  //       this.selectionManager.getHoveredNodeId() !== null ||
  //       this.selectionManager.getHoveredEdgeId() !== null
  //     ) {
  //       this.selectionManager.setHoveredNode(null)
  //       this.selectionManager.setHoveredEdge(null)
  //       needsRender = true
  //     }
  //   }

  //   if (needsRender) {
  //     this.requestRender()
  //   }
  // }

  // handleClick = (x, y) => {
  //   const hits = this.queryAtPoint(x, y)
  //   if (hits.length > 0) {
  //     const hit = hits[0]
  //     if (hit.type === "node") {
  //       if (this.selectionManager.isNodeSelected(hit.id)) {
  //         this.selectionManager.deselectNode(hit.id)
  //       } else {
  //         this.selectionManager.selectNode(hit.id,)
  //       }
  //     } else if (hit.type === "edge") {
  //       if (this.selectionManager.isEdgeSelected(hit.id)) {
  //         this.selectionManager.deselectEdge(hit.id)
  //       } else {
  //         this.selectionManager.selectEdge(hit.id)
  //       }
  //     }
  //     this.requestRender()
  //   }
  //   return hits
  // }

  updateCanvasSize(rect) {
    // const rect = this.canvas.getBoundingClientRect()
    const dpr = this.devicePixelRatio
    const w = Math.max(1, Math.floor(rect.width * dpr))
    const h = Math.max(1, Math.floor(rect.height * dpr))
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w
      this.canvas.height = h
    }
    this.requestRender([])
  }

  renderFrame(updataList) {
    if (!this.data || !this.painter) return

    this.selectionManager.applyToData(this.data)

    const transform = this.getTransform()
    const viewport = {
      width: this.canvas.width / this.devicePixelRatio,
      height: this.canvas.height / this.devicePixelRatio
    }
    this.painter.render(this.style, this.data, {
      transform,
      viewport,
      highlightStyle: this.highlightStyle,
      theme: this.theme
    }, updataList)
  }
}
