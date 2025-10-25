import type {
    BackendType,
    GraphStyle,
} from "../shared"
import { DefaultStyle, mergeStyle } from "../shared"
import { HitTester } from "../shared/HitTester"
import type { Renderer } from "../shared/Renderer"
import Painter from "./Painter"
import type { NodeLayer } from "./layers"

export class WebGL2Renderer implements Renderer {
    readonly backend: BackendType = "webgl2"
    readonly canvas: OffscreenCanvas
    readonly devicePixelRatio: number
    transform: RenderOptions["transform"] = { x: 0, y: 0, scale: 1 }
    hitTester?: HitTester

    painter!: Painter
    data?: RenderDate
    style: GraphStyle = DefaultStyle
    resizeObserver?: ResizeObserver
    rafPending = false
    theme: Theme = "light"

    constructor(canvas: OffscreenCanvas, devicePixelRatio: number) {
        this.canvas = canvas
        this.devicePixelRatio = devicePixelRatio
    }

    async initialize(): Promise<void> {
        this.painter = new Painter(this.canvas, "uniform-grid")
        await this.painter.initialize()

        const nodeLayer = this.painter.layers.get("nodes") as NodeLayer
        if (nodeLayer) {
            const edges = this.data?.edges ?? []
            const nodes = this.data?.nodes ?? []
            this.hitTester = new HitTester(nodes, edges)
        }
    }

    setData(data: RenderDate): this {
        this.data = data
        if (this.hitTester) {
            this.hitTester.updateNodeData(this.data.nodes)
            this.hitTester.updateEdgeData(this.data.edges)
        }
        this.renderFrame()
        return this
    }

    setHighlightData(highlightData: HitTestResult[]): this {
        if (this.data === undefined) return this

        this.data.highlightNodes = [];
        this.data.highlightEdges = [];
        for (let i = 0; i < highlightData.length; i++) {
            const item = highlightData[i]
            const { type, data } = item
            if (type === "node") {
                this.data.highlightNodes.push(data)
            } else if (type === "edge") {
                this.data.highlightEdges.push(data)
            }
        }
        this.renderFrame()
        return this
    }

    setFsgData(fsgData: RenderDate["fsg"]): this {
        if (this.data === undefined) return this

        this.data.fsg = fsgData
        this.renderFrame()
        return this
    }

    setDynamicNodes(dynamicNodes: RenderNode[]): this {
        if (this.data === undefined) return this

        this.data.markDynamic = dynamicNodes.length > 0 ? true : false
        this.renderFrame()
        return this
    }

    setTheme(theme: Theme): this {
        this.theme = theme
        this.renderFrame()
        return this
    }

    setTransform(transform: Transform): this {
        this.transform = transform
        this.requestRender()
        return this
    }

    setStyle(style: GraphStyle): this {
        this.style = mergeStyle(style)
        return this
    }

    requestRender(): void {
        if (this.rafPending) return
        this.rafPending = true
        requestAnimationFrame(() => {
            this.rafPending = false
            this.renderFrame()
        })
    }

    queryAtPoint(screenX: number, screenY: number): HitTestResult[] {
        if (!this.hitTester) return []
        return this.hitTester.queryAtPoint(screenX, screenY, this.transform)
    }

    updateCanvasSize(viewport: RenderOptions["viewport"]) {
        const w = Math.max(1, Math.floor(viewport.width * this.devicePixelRatio))
        const h = Math.max(1, Math.floor(viewport.height * this.devicePixelRatio))
        if (this.canvas.width !== w || this.canvas.height !== h) {
            this.canvas.width = w
            this.canvas.height = h
        }
        this.requestRender()
        return this
    }

    renderFrame() {
        if (this.data === undefined) return

        const viewport = {
            width: this.canvas.width / this.devicePixelRatio,
            height: this.canvas.height / this.devicePixelRatio
        }
        this.painter.render(this.style, this.data, {
            transform: this.transform,
            viewport,
            theme: this.theme
        })
    }

    destroy(): void { }
}
