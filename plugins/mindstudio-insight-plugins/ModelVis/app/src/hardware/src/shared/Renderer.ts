import type { HitTester } from "./HitTester"
import type { BackendType, GraphStyle, } from "./types"

export interface Renderer {
    readonly canvas: OffscreenCanvas
    readonly backend: BackendType
    readonly hitTester?: HitTester

    initialize(): Promise<void>
    setData(data: RenderDate): this
    setStyle(style: GraphStyle): this
    requestRender(updataList?: string[]): void
    queryAtPoint(screenX: number, screenY: number): HitTestResult[]
    setTransform(transform: Transform): this
    setTheme(theme: Theme): this
    updateCanvasSize(viewport: RenderOptions["viewport"]): this
    setHighlightData(highlightData: HitTestResult[]): this
    setDynamicNodes(dynamicNodes: RenderNode[]): this
    setFsgData(fsgData: RenderDate["fsg"]): this
    destroy(): void
}
